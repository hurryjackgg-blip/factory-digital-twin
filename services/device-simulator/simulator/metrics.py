"""设备指标生成。全部为纯函数：给定输入即得到确定的输出，便于单元测试。

指标键名是与前端展示层（``metricName`` / ``metricUnit``）的契约。前端多处用
``Object.entries(metrics)[0]`` 作为"关键参数"，因此**新指标只能追加在末尾**，
不能插到既有键之前。
"""
from __future__ import annotations

import math
import random
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

MODE_MOTION_FACTOR = {"AUTO": 1.0, "MANUAL": 0.08, "MAINTENANCE": 0.20}


def motion_factor(mode: str) -> float:
    """非自动模式下的限速系数：手动 8%，检修 20%。"""
    return MODE_MOTION_FACTOR.get(mode, 1.0)


@dataclass(frozen=True)
class ThermalModel:
    """电机温度模型。默认参数与 ``catalog/device-catalog.json`` 的 temperatureModel 一致。"""

    base_celsius: float = 54.0
    per_line_step_celsius: float = 4.0
    fault_offset_celsius: float = 19.0
    overheat_ramp_celsius: float = 30.0
    overheat_ramp_seconds: float = 8.0
    high_temperature_alarm_celsius: float = 75.0

    @classmethod
    def from_catalog(cls, data: Mapping[str, Any] | None) -> "ThermalModel":
        source = data or {}

        def pick(key: str, fallback: float) -> float:
            try:
                return float(source.get(key, fallback))
            except (TypeError, ValueError):
                return fallback

        return cls(
            base_celsius=pick("baseCelsius", cls.base_celsius),
            per_line_step_celsius=pick("perLineStepCelsius", cls.per_line_step_celsius),
            fault_offset_celsius=pick("faultOffsetCelsius", cls.fault_offset_celsius),
            overheat_ramp_celsius=pick("overheatRampCelsius", cls.overheat_ramp_celsius),
            overheat_ramp_seconds=pick("overheatRampSeconds", cls.overheat_ramp_seconds),
            high_temperature_alarm_celsius=pick("highTemperatureAlarmCelsius", cls.high_temperature_alarm_celsius),
        )

    def line_temperature_c(self, line_index: int, *, elapsed: float, noise: float,
                           overheat_active: bool = False, overheat_elapsed: float = 0.0) -> float:
        """产线热态基线。``OVERHEAT`` 时按爬升时间线性叠加，保证能稳定跨过告警阈值。"""
        base = self.base_celsius + self.per_line_step_celsius * line_index
        base += 5 * math.sin(elapsed / 13 + line_index) + noise
        if overheat_active:
            ramp_seconds = max(self.overheat_ramp_seconds, 0.001)
            progress = min(max(overheat_elapsed / ramp_seconds, 0.0), 1.0)
            base += self.overheat_ramp_celsius * progress
        return base

    def device_temperature_c(self, line_temperature: float, *, faulted: bool) -> float:
        """故障设备额外发热；不再像旧版本那样把整条产线一起加温。"""
        return line_temperature + (self.fault_offset_celsius if faulted else 0.0)

    def reaches_high_temperature_alarm(self, temperature_c: float) -> bool:
        return temperature_c >= self.high_temperature_alarm_celsius


@dataclass(frozen=True)
class ProcessContext:
    device_type: str
    line_index: int
    running: bool
    elapsed: float
    temperature_c: float
    product_count: int
    limit_factor: float = 1.0
    overheat_active: bool = False
    jog_remaining_ms: int | None = None
    rng: random.Random | None = None

    def jitter(self, spread: float) -> float:
        generator = self.rng or random
        return generator.uniform(-spread, spread)


def process_metrics(ctx: ProcessContext) -> dict[str, Any]:
    """工序设备指标。键顺序即前端展示顺序，新增指标追加在末尾。"""
    device_type, line_index, running = ctx.device_type, ctx.line_index, ctx.running
    phase = ctx.elapsed / (7 + line_index)
    factor = ctx.limit_factor
    metrics: dict[str, Any]

    if device_type == "CONVEYOR":
        metrics = {
            "speed": round((1.55 + line_index * .12 + .12 * math.sin(phase)) * factor, 3) if running else 0,
            "productCount": ctx.product_count,
            "cycleTime": round(4.8 - line_index * .35, 2),
        }
    elif device_type == "MOTOR":
        metrics = {
            "temperature": round(ctx.temperature_c, 2),
            "current": round((5.4 + line_index * .45 + ctx.jitter(.25)) * factor, 2) if running else 0,
            "speed": round((1420 + line_index * 55 + ctx.jitter(12)) * factor, 1) if running else 0,
            "power": round((3.6 + line_index * .4) * factor, 2) if running else 0,
        }
        metrics["overheatActive"] = bool(ctx.overheat_active)
    elif device_type == "FEEDER":
        metrics = {
            "speed": round((28 + line_index * 3 + ctx.jitter(1)) * factor, 1) if running else 0,
            "detected": running,
        }
    elif device_type == "VISION":
        metrics = {
            "passRate": round(99.35 - line_index * .18 + ctx.jitter(.08), 2),
            "detected": running and int(ctx.elapsed) % 3 != 0,
        }
    elif device_type == "ROBOT":
        metrics = {
            "cycleTime": round(3.8 + line_index * .25 + ctx.jitter(.08), 2),
            "pressure": round(.58 + ctx.jitter(.02), 2),
        }
    elif device_type == "WEIGH":
        metrics = {"weight": round(2.45 + ctx.jitter(.04), 3), "passRate": 99.1}
    elif device_type == "SORTER":
        metrics = {"cycleTime": round(2.8 + ctx.jitter(.06), 2), "pressure": .6}
    elif device_type in ("PACKER", "PALLETIZER"):
        metrics = {"productCount": ctx.product_count, "cycleTime": round(5.2 + line_index * .3, 2)}
    else:
        metrics = {"detected": running}

    if ctx.jog_remaining_ms is not None:
        metrics["jogRemainingMs"] = int(ctx.jog_remaining_ms)
    return metrics


@dataclass(frozen=True)
class SafetyContext:
    device_type: str
    line_index: int
    event: str | None
    mode: str
    priority: str
    interlock: bool
    main_power: bool
    ups_active: bool
    state_saved: bool
    manual_reset_required: bool
    rcd_tripped: bool
    alarm_horn: bool
    fire_exhaust: bool
    sprinkler: bool
    cause: str
    manual_next_device: str | None
    manual_cycle_count: int = 0
    last_command: str | None = None
    last_command_reason: str | None = None


def safety_metrics(ctx: SafetyContext) -> dict[str, Any]:
    """安全设备指标。`SAFETY_PLC` 承担整线状态汇总，是前端安全页的数据源。"""
    device_type, event, line_index = ctx.device_type, ctx.event, ctx.line_index
    if device_type == "PHOTOELECTRIC":
        return {"blocked": event == "FOREIGN_OBJECT", "responseMs": 18}
    if device_type == "PRESSURE":
        return {"load": 86.4 if event == "FOREIGN_OBJECT" else round(31 + line_index * 2.6, 1), "threshold": 70}
    if device_type == "METAL_DETECTOR":
        return {"metalDetected": event == "FOREIGN_OBJECT", "sensitivity": 92}
    if device_type == "LIGHT_CURTAIN":
        return {"blocked": event == "HUMAN_INTRUSION", "responseMs": 12, "safetyLevel": "Type 4"}
    if device_type == "SMOKE":
        return {"smoke": 82 if event == "FIRE" else 3, "threshold": 35}
    if device_type == "HEAT":
        return {"temperature": 88 if event == "FIRE" else round(29 + line_index * 1.2, 1), "threshold": 68}
    if device_type == "GAS":
        return {"lel": 38 if event == "FIRE" else 1, "threshold": 20}
    if device_type == "POWER_MONITOR":
        voltage = 0 if event == "POWER_LOSS" else (152 if event == "VOLTAGE_SAG" else 380)
        return {"voltage": voltage, "frequency": 50, "upsActive": ctx.ups_active, "stateSaved": ctx.state_saved}
    if device_type == "LEAKAGE":
        return {"leakageCurrent": 46 if event == "LEAKAGE" else 2.1,
                "tripThreshold": 30, "rcdTripped": ctx.rcd_tripped}
    return {
        "mode": ctx.mode, "safetyEvent": event or "NONE", "priority": ctx.priority,
        "interlockActive": ctx.interlock, "mainPower": ctx.main_power,
        "upsActive": ctx.ups_active, "stateSaved": ctx.state_saved,
        "manualResetRequired": ctx.manual_reset_required, "alarmHorn": ctx.alarm_horn,
        "fireExhaust": ctx.fire_exhaust, "sprinkler": ctx.sprinkler,
        "speedLimit": 0.2 if ctx.mode == "MAINTENANCE" else (0.08 if ctx.mode == "MANUAL" else 1.0),
        "jogOnly": ctx.mode in ("MANUAL", "MAINTENANCE"),
        "processInterlockBypass": ctx.mode == "MAINTENANCE",
        "manualNextDevice": ctx.manual_next_device or "无",
        "processGate": "按工艺顺序放行" if ctx.mode == "MANUAL" else ("检修可选择任意单机" if ctx.mode == "MAINTENANCE" else "全线自动联动"),
        "humanProtectionBypassable": False, "cause": ctx.cause,
        "manualCycleCount": int(ctx.manual_cycle_count),
        "lastCommand": ctx.last_command or "无",
        "lastCommandReason": ctx.last_command_reason or "无",
    }
