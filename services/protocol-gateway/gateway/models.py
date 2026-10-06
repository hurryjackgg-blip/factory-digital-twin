from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class NormalizedTelemetry:
    device_code: str
    device_type: str
    status: str
    metrics: dict[str, Any] = field(default_factory=dict)
    source_protocol: str = "UNKNOWN"
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "deviceCode": self.device_code,
            "deviceType": self.device_type,
            "status": self.status,
            "metrics": self.metrics,
            "sourceProtocol": self.source_protocol,
            "timestamp": self.timestamp,
        }
