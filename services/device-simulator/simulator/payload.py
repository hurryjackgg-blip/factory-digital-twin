from datetime import datetime, timezone
from typing import Any


def telemetry(device_code: str, device_type: str, status: str, metrics: dict[str, Any],
              line_code: str = "LINE_001", device_name: str | None = None) -> dict[str, Any]:
    return {
        "deviceCode": device_code,
        "deviceName": device_name or device_code,
        "deviceType": device_type,
        "lineCode": line_code,
        "status": status,
        "metrics": metrics,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
