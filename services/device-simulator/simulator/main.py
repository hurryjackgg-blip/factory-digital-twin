"""设备模拟器入口。

职责边界：本文件只做编排（读取配置与清单 → 建状态 → 连 MQTT → 循环发布/收指令），
业务逻辑在 ``state`` / ``metrics`` / ``engine`` 中，可以脱离 MQTT 单元测试。

运行：

    python -m simulator.main

常用环境变量见 ``simulator/config.py`` 与 ``services/device-simulator/README.md``。
"""
from __future__ import annotations

import random
import signal
import sys
import threading
import time
from contextlib import nullcontext
from typing import Any

from .catalog import Catalog, CatalogError, load_catalog
from .config import Settings, load_settings
from .engine import build_telemetry_batch, command_ack_topic, safety_device_type_count
from .payload import command_ack as command_ack_payload
from .payload import simulator_status
from .publisher import SimulatorPublisher
from .state import LineState, apply_command, new_line_state


def build_states(catalog: Catalog, settings: Settings, line_codes: tuple[str, ...]) -> dict[str, LineState]:
    order = {code: index for index, code in enumerate(catalog.line_codes)}
    return {
        code: new_line_state(catalog.line(code), index=order[code], jog_duration_ms=settings.jog_duration_ms)
        for code in line_codes
    }


def _coerce_duration(payload: dict[str, Any]) -> int | None:
    raw = payload.get("durationMs", payload.get("duration_ms"))
    if raw is None or isinstance(raw, bool):
        return None
    try:
        return int(float(raw))
    except (TypeError, ValueError):
        return None


def process_command(catalog: Catalog, states: dict[str, LineState], line_code: str,
                    device_code: str, payload: dict[str, Any], *, now: float) -> tuple[dict[str, Any], bool]:
    """执行一条指令，返回 (回执报文, 是否接受)。任何分支都会产生回执。"""
    line = catalog.line_or_none(line_code)
    command = payload.get("command")
    if line is None:
        accepted, code, reason = False, "UNKNOWN_LINE", f"未知产线 {line_code}"
        mode = "UNKNOWN"
    elif not isinstance(command, str):
        accepted, code, reason = False, "UNKNOWN_COMMAND", "command 字段必须是字符串"
        mode = states[line.code].mode
    else:
        state = states[line.code]
        outcome = apply_command(line, state, device_code, command, now=now,
                                duration_ms=_coerce_duration(payload))
        accepted, code, reason = outcome.accepted, outcome.code, outcome.reason
        mode = state.mode
    ack = command_ack_payload(line_code, device_code,
                              command if isinstance(command, str) else str(command),
                              accepted, code, reason, mode)
    return ack, accepted


class CommandRouter:
    """把 MQTT 指令桥接到状态机，并把回执发回 ``factory/{line}/{device}/command-ack``。

    ``lock`` 与主循环共用同一把可重入锁：指令回调运行在 paho 网络线程，主循环在主线程，
    两边都会读写同一个 :class:`LineState`。传入 ``None`` 表示不加锁（单元测试用）。
    """

    def __init__(self, catalog: Catalog, states: dict[str, LineState], publisher: Any, *,
                 lock: threading.RLock | None = None, log=print, clock=time.monotonic):
        self.catalog = catalog
        self.states = states
        self.publisher = publisher
        self.lock = lock
        self.log = log
        self.clock = clock

    def __call__(self, line_code: str, device_code: str, payload: dict[str, Any]) -> None:
        with (self.lock if self.lock is not None else nullcontext()):
            ack, accepted = process_command(self.catalog, self.states, line_code, device_code, payload,
                                            now=self.clock())
        self.log(f"[指令] {line_code}/{device_code} {payload.get('command')!r} -> "
                 f"{'接受' if accepted else '拒绝'}（{ack['code']}）：{ack['reason']}")
        self.publisher.publish_payload(command_ack_topic(line_code, device_code), ack,
                                       qos=self.publisher.settings.qos_command_ack)


def run(*, settings: Settings | None = None, catalog: Catalog | None = None,
        publisher: Any | None = None, install_signal_handlers: bool = True) -> int:
    """启动模拟器主循环。返回进程退出码。"""
    config = settings or load_settings()
    try:
        catalog = catalog or load_catalog(config.catalog_path)
    except CatalogError as error:
        print(f"启动失败：{error}")
        return 2

    line_codes = config.lines_to_run(catalog.line_codes)
    if not line_codes:
        print(f"启动失败：SIM_LINES={','.join(config.enabled_lines)} 与设备清单不匹配")
        return 2

    states = build_states(catalog, config, line_codes)
    rng = random.Random(config.seed)
    safety_count = safety_device_type_count(catalog)
    process_count = catalog.process_device_count

    offline = simulator_status(config.client_id, False, catalog.line_codes,
                               process_count, safety_count, config.tick_seconds)
    if publisher is None:
        publisher = SimulatorPublisher(config, offline_payload=offline)
    state_lock = threading.RLock()
    publisher.command_handler = CommandRouter(catalog, states, publisher, lock=state_lock)
    if not publisher.connect():
        return 1

    print(f"设备模拟器已启动：{len(line_codes)} 条产线、"
          f"{process_count} 台工序设备、{safety_count} 台安全设备；"
          f"周期 {config.tick_seconds}s，随机种子 {config.seed if config.seed is not None else '未固定'}")
    print(f"遥测主题 factory/<line>/<device>/telemetry；回执主题 factory/<line>/<device>/command-ack；"
          f"心跳主题 {config.status_topic}（retain）")

    stop = threading.Event()

    def _request_stop(signum, _frame):
        print(f"收到信号 {signum}，准备退出……")
        stop.set()

    if install_signal_handlers and threading.current_thread() is threading.main_thread():
        for name in ("SIGINT", "SIGTERM"):
            handler = getattr(signal, name, None)
            if handler is None:
                continue
            try:
                signal.signal(handler, _request_stop)
            except (ValueError, OSError):
                pass

    started_at = previous_tick = time.monotonic()
    heartbeat_at = started_at
    ticks = 0
    try:
        while not stop.is_set():
            with state_lock:
                now = time.monotonic()
                dt = max(0.0, now - previous_tick)
                previous_tick = now
                batch = build_telemetry_batch(catalog=catalog, states=states, now=now, dt=dt,
                                              elapsed=now - started_at, rng=rng, line_codes=line_codes,
                                              qos=config.qos_telemetry)
            publisher.publish_many(batch)
            ticks += 1
            if now - heartbeat_at >= config.heartbeat_seconds:
                heartbeat = simulator_status(config.client_id, True, catalog.line_codes,
                                             process_count, safety_count, config.tick_seconds)
                heartbeat["publishFailures"] = getattr(publisher, "failures", 0)
                publisher.publish_payload(config.status_topic, heartbeat, qos=1, retain=True)
                heartbeat_at = now
            if config.max_ticks and ticks >= config.max_ticks:
                break
            time.sleep(config.tick_seconds)
    except KeyboardInterrupt:
        print("收到 Ctrl+C，准备退出……")
    finally:
        publisher.shutdown()
    return 0


def main() -> None:
    sys.exit(run())


if __name__ == "__main__":
    main()
