"""点位映射配置加载器。

读取 ``catalog/protocol-mapping.json``，把设备指标到 Modbus 寄存器 / OPC UA 节点的
映射解析为强类型配置对象，供协议适配器使用。所有点位都来自配置，网关代码不写死地址。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ModbusPoint:
    metric: str
    address: int
    type: str = "uint16"   # uint16 / int16 / uint32 / float32
    scale: float = 1.0

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "ModbusPoint":
        return cls(
            metric=d["metric"],
            address=int(d["address"]),
            type=d.get("type", "uint16"),
            scale=float(d.get("scale", 1.0)),
        )


@dataclass
class OpcUaPoint:
    metric: str
    node: str

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "OpcUaPoint":
        return cls(metric=d["metric"], node=d["node"])


@dataclass
class DeviceMapping:
    device_code: str
    device_type: str
    line_code: str | None = None
    device_name: str | None = None
    model_code: str | None = None    # 三维模型资产码，见 catalog/model-mapping.json
    unit_id: int | None = None      # modbus 从站地址
    points: list[Any] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict[str, Any], protocol: str) -> "DeviceMapping":
        point_cls = ModbusPoint if protocol == "modbus_tcp" else OpcUaPoint
        return cls(
            device_code=d["device_code"],
            device_type=d.get("device_type", "UNKNOWN"),
            line_code=d.get("line_code"),
            device_name=d.get("device_name"),
            model_code=d.get("model_code"),
            unit_id=int(d["unit_id"]) if d.get("unit_id") is not None else None,
            points=[point_cls.from_dict(p) for p in d.get("points", [])],
        )


@dataclass
class AdapterConfig:
    name: str
    protocol: str                    # modbus_tcp / opc_ua
    host: str | None = None
    port: int | None = None
    url: str | None = None
    poll_seconds: float = 1.0
    devices: list[DeviceMapping] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "AdapterConfig":
        protocol = d["protocol"]
        return cls(
            name=d.get("name", protocol),
            protocol=protocol,
            host=d.get("host"),
            port=int(d["port"]) if d.get("port") is not None else None,
            url=d.get("url"),
            poll_seconds=float(d.get("poll_seconds", 1.0)),
            devices=[DeviceMapping.from_dict(x, protocol) for x in d.get("devices", [])],
        )


@dataclass
class MappingConfig:
    adapters: list[AdapterConfig]

    @classmethod
    def load(cls, path: str | Path) -> "MappingConfig":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        adapters = [AdapterConfig.from_dict(x) for x in raw.get("adapters", [])]
        return cls(adapters=adapters)
