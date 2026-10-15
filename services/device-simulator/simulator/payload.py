"""MQTT 消息体构造函数。

字段名（camelCase）是模拟器与后端、前端之间的契约，不要单方面修改：

- 遥测：``factory/{lineCode}/{deviceCode}/telemetry``
- 指令回执：``factory/{lineCode}/{deviceCode}/command-ack``
- 模拟器心跳：``factory/system/simulator/status``（retain，含离线遗嘱）
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def telemetry(device_code: str, device_type: str, status: str, metrics: dict[str, Any],
              line_code: str = "LINE_001", device_name: str | None = None,
              timestamp: str | None = None) -> dict[str, Any]:
    return {
        "deviceCode": device_code,
        "deviceName": device_name or device_code,
        "deviceType": device_type,
        "lineCode": line_code,
        "status": status,
        "metrics": metrics,
        "timestamp": timestamp or now_iso(),
    }


def command_ack(line_code: str, device_code: str, command: str, accepted: bool, code: str,
                reason: str, mode: str, timestamp: str | None = None) -> dict[str, Any]:
    """指令执行结果。后端把它转发到 WebSocket ``/topic/command-ack``。"""
    return {
        "lineCode": line_code,
        "deviceCode": device_code,
        "command": command,
        "accepted": bool(accepted),
        "code": code,
        "reason": reason,
        "mode": mode,
        "timestamp": timestamp or now_iso(),
    }


def simulator_status(client_id: str, online: bool, line_codes: tuple[str, ...],
                     process_device_count: int, safety_device_count: int,
                     tick_seconds: float, timestamp: str | None = None) -> dict[str, Any]:
    """心跳与遗嘱共用同一结构，``online=false`` 由 MQTT 遗嘱在异常断开时发布。"""
    return {
        "clientId": client_id,
        "online": bool(online),
        "lineCodes": list(line_codes),
        "processDeviceCount": process_device_count,
        "safetyDeviceCount": safety_device_count,
        "telemetryPerSecond": int(round((process_device_count + safety_device_count) / max(tick_seconds, 0.001))),
        "tickSeconds": tick_seconds,
        "timestamp": timestamp or now_iso(),
    }
