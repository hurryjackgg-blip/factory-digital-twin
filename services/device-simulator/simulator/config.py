"""设备模拟器的运行配置。

所有可调参数都通过环境变量注入，默认值保证开箱即用。测试通过传入自定义的
``environ`` 映射来覆盖配置，不需要修改真实环境变量。
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

DEFAULT_BROKER_HOST = "localhost"
DEFAULT_BROKER_PORT = 1883
DEFAULT_CLIENT_ID = "device-simulator"
DEFAULT_TICK_SECONDS = 1.0
DEFAULT_JOG_DURATION_MS = 3000
DEFAULT_HEARTBEAT_SECONDS = 10.0
DEFAULT_CONNECT_RETRIES = 30
DEFAULT_CONNECT_RETRY_DELAY_SECONDS = 2.0
DEFAULT_STATUS_TOPIC = "factory/system/simulator/status"

MIN_TICK_SECONDS = 0.1
MAX_TICK_SECONDS = 60.0
MIN_JOG_DURATION_MS = 200
MAX_JOG_DURATION_MS = 60000


def _float(environ: Mapping[str, str], key: str, default: float, minimum: float, maximum: float) -> float:
    raw = environ.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return default
    return min(max(value, minimum), maximum)


def _int(environ: Mapping[str, str], key: str, default: int, minimum: int, maximum: int) -> int:
    raw = environ.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        value = int(float(raw))
    except (TypeError, ValueError):
        return default
    return min(max(value, minimum), maximum)


def _enabled_lines(environ: Mapping[str, str]) -> tuple[str, ...]:
    raw = environ.get("SIM_LINES")
    if raw is None or str(raw).strip() == "":
        return ()
    return tuple(item.strip() for item in str(raw).split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    """模拟器运行参数。``enabled_lines`` 为空表示启用清单中的全部产线。"""

    broker_host: str = DEFAULT_BROKER_HOST
    broker_port: int = DEFAULT_BROKER_PORT
    client_id: str = DEFAULT_CLIENT_ID
    tick_seconds: float = DEFAULT_TICK_SECONDS
    seed: int | None = None
    enabled_lines: tuple[str, ...] = ()
    catalog_path: str | None = None
    jog_duration_ms: int = DEFAULT_JOG_DURATION_MS
    heartbeat_seconds: float = DEFAULT_HEARTBEAT_SECONDS
    connect_retries: int = DEFAULT_CONNECT_RETRIES
    connect_retry_delay_seconds: float = DEFAULT_CONNECT_RETRY_DELAY_SECONDS
    status_topic: str = DEFAULT_STATUS_TOPIC
    max_ticks: int = 0
    qos_telemetry: int = 0
    qos_command_ack: int = 1

    def lines_to_run(self, all_codes: tuple[str, ...]) -> tuple[str, ...]:
        """返回本次实际启用的产线编号，保持清单顺序。"""
        if not self.enabled_lines:
            return all_codes
        wanted = set(self.enabled_lines)
        return tuple(code for code in all_codes if code in wanted)


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """从环境变量读取配置，非法值自动回落到默认值。"""
    env = os.environ if environ is None else environ
    seed_raw = env.get("SIM_SEED")
    seed: int | None = None
    if seed_raw is not None and str(seed_raw).strip() != "":
        try:
            seed = int(seed_raw)
        except (TypeError, ValueError):
            seed = None

    client_id = str(env.get("SIM_CLIENT_ID") or "").strip()
    if not client_id:
        # 默认带进程号，避免同时跑多个实例时 MQTT 互相踢掉对方。
        client_id = f"{DEFAULT_CLIENT_ID}-{os.getpid()}"

    catalog_path = str(env.get("SIM_CATALOG_PATH") or "").strip() or None

    return Settings(
        broker_host=str(env.get("MQTT_BROKER_HOST") or DEFAULT_BROKER_HOST),
        broker_port=_int(env, "MQTT_BROKER_PORT", DEFAULT_BROKER_PORT, 1, 65535),
        client_id=client_id,
        tick_seconds=_float(env, "SIM_TICK_SECONDS", DEFAULT_TICK_SECONDS, MIN_TICK_SECONDS, MAX_TICK_SECONDS),
        seed=seed,
        enabled_lines=_enabled_lines(env),
        catalog_path=catalog_path,
        jog_duration_ms=_int(env, "SIM_JOG_DURATION_MS", DEFAULT_JOG_DURATION_MS,
                             MIN_JOG_DURATION_MS, MAX_JOG_DURATION_MS),
        heartbeat_seconds=_float(env, "SIM_HEARTBEAT_SECONDS", DEFAULT_HEARTBEAT_SECONDS, 1.0, 3600.0),
        connect_retries=_int(env, "SIM_CONNECT_RETRIES", DEFAULT_CONNECT_RETRIES, 1, 1000),
        connect_retry_delay_seconds=_float(env, "SIM_CONNECT_RETRY_DELAY_SECONDS",
                                           DEFAULT_CONNECT_RETRY_DELAY_SECONDS, 0.1, 60.0),
        status_topic=str(env.get("SIM_STATUS_TOPIC") or DEFAULT_STATUS_TOPIC),
        max_ticks=_int(env, "SIM_MAX_TICKS", 0, 0, 10_000_000),
        qos_telemetry=_int(env, "SIM_QOS_TELEMETRY", 0, 0, 2),
        qos_command_ack=_int(env, "SIM_QOS_COMMAND_ACK", 1, 0, 2),
    )
