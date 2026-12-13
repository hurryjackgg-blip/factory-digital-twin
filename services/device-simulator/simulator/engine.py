"""遥测批量生成。

``build_telemetry_batch`` 是纯函数：给定状态和时钟，返回本轮要发布的所有消息。
``main`` 只负责循环、发布和收指令，业务逻辑全部在 ``state`` / ``metrics`` / 本模块里，
因此可以在没有 MQTT 代理的情况下完整测试。
"""
from __future__ import annotations

import random
from typing import Any, NamedTuple

from .catalog import Catalog, device_code
from .metrics import ProcessContext, SafetyContext, ThermalModel, motion_factor, process_metrics, safety_metrics
from .payload import telemetry as telemetry_payload
from .state import (
    MODE_AUTO,
    LineState,
    device_status,
    expire_jog,
    is_auto_running,
    jog_remaining_ms,
    safety_device_status,
    update_run_clock,
)

TOPIC_PREFIX = "factory"


def telemetry_topic(line_code: str, device_code_value: str) -> str:
    return f"{TOPIC_PREFIX}/{line_code}/{device_code_value}/telemetry"


def command_topic(line_code: str, device_code_value: str) -> str:
    return f"{TOPIC_PREFIX}/{line_code}/{device_code_value}/command"


def command_ack_topic(line_code: str, device_code_value: str) -> str:
    return f"{TOPIC_PREFIX}/{line_code}/{device_code_value}/command-ack"


class Outgoing(NamedTuple):
    """待发布消息。``retain`` 仅用于心跳/遗嘱这类状态消息。"""

    topic: str
    payload: dict[str, Any]
    qos: int = 0
    retain: bool = False


def _thermal(catalog: Catalog) -> ThermalModel:
    return ThermalModel.from_catalog(catalog.temperature_model)


def _lines_to_simulate(catalog: Catalog, states: dict[str, LineState],
                       line_codes: tuple[str, ...] | None) -> set[str]:
    """确定本轮要生成哪些产线的遥测。

    - 未显式指定 ``line_codes``：以调用方提供的状态为准（调用方建了哪几条线的状态就模拟哪几条）；
    - 显式指定了 ``line_codes``：这些产线必须有状态，否则是调用方的装配错误，直接报错。
    """
    if line_codes is None:
        return {code for code in catalog.line_codes if code in states}
    missing = [code for code in line_codes if code not in states]
    if missing:
        raise ValueError(f"缺少产线状态：{', '.join(missing)}")
    unknown = [code for code in line_codes if catalog.line_or_none(code) is None]
    if unknown:
        raise ValueError(f"设备清单中没有产线：{', '.join(unknown)}")
    return set(line_codes)


def build_telemetry_batch(*, catalog: Catalog, states: dict[str, LineState], now: float, dt: float,
                          elapsed: float, rng: random.Random | None = None,
                          line_codes: tuple[str, ...] | None = None,
                          thermal: ThermalModel | None = None, qos: int = 0,
                          timestamp: str | None = None) -> list[Outgoing]:
    """生成一轮遥测。

    - 先让到期的点动自动结束（点动是瞬时动作，不会一直转下去）；
    - 产量只在自动联动或点动时累加；
    - 工序设备状态优先反映故障，其次反映安全联锁。
    """
    generator = rng or random.Random()
    model = thermal or _thermal(catalog)
    enabled = _lines_to_simulate(catalog, states, line_codes)
    batch: list[Outgoing] = []

    # 产线序号取自清单顺序，而不是"本次启用的第几条"，
    # 这样用 SIM_LINES 只跑一条产线时，它的温度基线和产量基数不会发生变化。
    for line_index, code in enumerate(catalog.line_codes):
        if code not in enabled:
            continue
        line = catalog.line(code)
        state = states[line.code]
        expire_jog(state, now)
        update_run_clock(state, now, dt)

        auto_running = is_auto_running(state)
        jogging = state.jog_device is not None and not state.interlock and state.main_power
        spinning = auto_running or jogging
        if spinning:
            factor = 1.0 if state.mode == MODE_AUTO else motion_factor(state.mode)
            state.product_count += dt * line.production_rate_per_second * factor

        overheat_elapsed = 0.0
        if state.overheat_active and state.overheat_started_at is not None:
            overheat_elapsed = max(0.0, now - state.overheat_started_at)
        line_temperature = model.line_temperature_c(
            line_index, elapsed=elapsed, noise=generator.uniform(-.7, .7),
            overheat_active=state.overheat_active, overheat_elapsed=overheat_elapsed)

        affected_types = set(catalog.safety_event_devices.get(state.safety_event or "", ()))
        line_interlocked = state.interlock or bool(state.device_faults)

        for device in line.devices:
            device_running = auto_running or state.jog_device == device.code
            status = device_status(state, device.code, running=device_running, interlocked=state.interlock)
            temperature = model.device_temperature_c(
                line_temperature, faulted=device.code in state.device_faults)
            remaining = jog_remaining_ms(state, now) if state.jog_device == device.code else None
            metrics = process_metrics(ProcessContext(
                device_type=device.type,
                line_index=line_index,
                running=device_running,
                elapsed=elapsed,
                temperature_c=temperature,
                product_count=int(state.product_count),
                limit_factor=motion_factor(state.mode) if device_running and state.mode != MODE_AUTO else 1.0,
                overheat_active=state.overheat_active and device.type == "MOTOR",
                jog_remaining_ms=remaining,
                rng=generator,
            ))
            metrics.update({
                "mode": state.mode,
                "faultSource": device.code in state.device_faults,
                "lineInterlocked": line_interlocked,
            })
            if device.type == "CONVEYOR":
                metrics["runSeconds"] = round(state.run_seconds, 3)
            batch.append(Outgoing(telemetry_topic(line.code, device.code),
                                  telemetry_payload(device.code, device.type, status, metrics,
                                                    line_code=line.code, device_name=device.name,
                                                    timestamp=timestamp), qos))

        for device in line.safety_devices:
            status = safety_device_status(device.type, affected_types=affected_types,
                                          interlock=state.interlock)
            metrics = safety_metrics(SafetyContext(
                device_type=device.type,
                line_index=line_index,
                event=state.safety_event,
                mode=state.mode,
                priority=state.priority,
                interlock=state.interlock,
                main_power=state.main_power,
                ups_active=state.ups_active,
                state_saved=state.state_saved,
                manual_reset_required=state.manual_reset_required,
                rcd_tripped=state.rcd_tripped,
                alarm_horn=state.alarm_horn,
                fire_exhaust=state.fire_exhaust,
                sprinkler=state.sprinkler,
                cause=state.cause,
                manual_next_device=state.manual_next_device,
                manual_cycle_count=state.manual_cycle_count,
                last_command=state.last_command,
                last_command_reason=state.last_command_reason,
            ))
            batch.append(Outgoing(telemetry_topic(line.code, device.code),
                                  telemetry_payload(device.code, device.type, status, metrics,
                                                    line_code=line.code, device_name=device.name,
                                                    timestamp=timestamp), qos))

    return batch


def all_device_codes(catalog: Catalog) -> dict[str, str]:
    """设备编号 -> 产线编号，用于指令路由前的快速校验。"""
    mapping: dict[str, str] = {}
    for line in catalog.lines:
        for device in (*line.devices, *line.safety_devices):
            mapping[device.code] = line.code
    return mapping


def safety_device_type_count(catalog: Catalog) -> int:
    return sum(len(line.safety_devices) for line in catalog.lines)


__all__ = [
    "Outgoing",
    "all_device_codes",
    "build_telemetry_batch",
    "command_ack_topic",
    "command_topic",
    "device_code",
    "safety_device_type_count",
    "telemetry_topic",
]
