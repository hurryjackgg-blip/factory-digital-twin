"""读取 ``catalog/device-catalog.json``，提供产线与设备定义。"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

CATALOG_RELATIVE_PATH = Path("catalog") / "device-catalog.json"
_SEARCH_DEPTH = 6


class CatalogError(RuntimeError):
    """清单文件缺失或结构非法。"""


def device_code(device_type: str, line_code: str) -> str:
    """设备编号规则：``<类型>_<产线编号后三位>``。"""
    return f"{device_type}_{line_code[-3:]}"


def default_catalog_path(start: Path | None = None) -> Path | None:
    """向上查找仓库内的清单文件，便于本地开发直接运行。"""
    origin = (start or Path(__file__).resolve()).resolve()
    if origin.is_file():
        origin = origin.parent
    for parent in [origin, *origin.parents[:_SEARCH_DEPTH]]:
        candidate = parent / CATALOG_RELATIVE_PATH
        if candidate.is_file():
            return candidate
    return None


@dataclass(frozen=True)
class DeviceSpec:
    type: str
    name: str
    code: str
    process_step: int
    line_code: str


@dataclass(frozen=True)
class LineSpec:
    code: str
    name: str
    product: str
    shift: str
    color: str
    capacity: int
    production_rate_per_second: float
    devices: tuple[DeviceSpec, ...]
    safety_devices: tuple[DeviceSpec, ...]

    @property
    def process_codes(self) -> tuple[str, ...]:
        return tuple(device.code for device in self.devices)

    @property
    def safety_codes(self) -> tuple[str, ...]:
        return tuple(device.code for device in self.safety_devices)

    def device(self, code: str) -> DeviceSpec | None:
        for device in self.devices:
            if device.code == code:
                return device
        return None

    def process_index(self, code: str) -> int:
        """返回设备在工艺顺序中的下标；不属于本产线工序时返回 -1。"""
        for index, device in enumerate(self.devices):
            if device.code == code:
                return index
        return -1


@dataclass(frozen=True)
class DisplayLine:
    """前端展示用的产线：可以把多条源产线合并成一条（例如压印线合并 LINE_001 + LINE_002）。"""

    code: str
    name: str
    source_lines: tuple[str, ...]
    product: str
    capacity: int
    shift: str


@dataclass(frozen=True)
class Catalog:
    version: int
    updated_at: str
    lines: tuple[LineSpec, ...]
    temperature_model: dict
    safety_event_devices: dict[str, tuple[str, ...]]
    display_lines: tuple[DisplayLine, ...] = ()

    def line(self, code: str) -> LineSpec:
        for line in self.lines:
            if line.code == code:
                return line
        raise KeyError(f"清单中没有产线 {code}")

    def line_or_none(self, code: str) -> LineSpec | None:
        for line in self.lines:
            if line.code == code:
                return line
        return None

    @property
    def line_codes(self) -> tuple[str, ...]:
        return tuple(line.code for line in self.lines)

    @property
    def telemetry_per_tick(self) -> int:
        return sum(len(line.devices) + len(line.safety_devices) for line in self.lines)

    @property
    def process_device_count(self) -> int:
        return sum(len(line.devices) for line in self.lines)


def _require(payload: dict, key: str, where: str):
    if key not in payload:
        raise CatalogError(f"{where} 缺少字段 {key}")
    return payload[key]


def _device_specs(raw_devices: list[dict], line_code: str, where: str) -> tuple[DeviceSpec, ...]:
    specs = []
    for index, raw in enumerate(raw_devices):
        device_type = str(_require(raw, "type", where))
        specs.append(DeviceSpec(
            type=device_type,
            name=str(_require(raw, "name", where)),
            code=device_code(device_type, line_code),
            process_step=index + 1,
            line_code=line_code,
        ))
    return tuple(specs)


def parse_catalog(payload: dict) -> Catalog:
    """把 JSON 字典解析为 :class:`Catalog`。"""
    if not isinstance(payload, dict):
        raise CatalogError("清单根节点必须是 JSON 对象")
    lines = []
    for raw_line in payload.get("lines") or []:
        line_code = str(_require(raw_line, "code", "lines[]"))
        devices = _device_specs(raw_line.get("devices") or [], line_code, f"lines[{line_code}]")
        if not devices:
            raise CatalogError(f"产线 {line_code} 没有定义工序设备")
        safety = _device_specs(payload.get("safetyDevices") or [], line_code, "safetyDevices[]")
        lines.append(LineSpec(
            code=line_code,
            name=str(raw_line.get("name") or line_code),
            product=str(raw_line.get("product") or ""),
            shift=str(raw_line.get("shift") or ""),
            color=str(raw_line.get("color") or "#1ba6a6"),
            capacity=int(raw_line.get("capacity") or 0),
            production_rate_per_second=float(raw_line.get("productionRatePerSecond") or 0.0),
            devices=devices,
            safety_devices=safety,
        ))
    if not lines:
        raise CatalogError("清单没有定义任何产线")

    safety_events = {
        str(event): tuple(str(item) for item in types)
        for event, types in (payload.get("safetyEventDevices") or {}).items()
    }
    display_lines = tuple(
        DisplayLine(
            code=str(_require(raw, "code", "displayLines[]")),
            name=str(raw.get("name") or ""),
            source_lines=tuple(str(item) for item in (raw.get("sourceLines") or ())),
            product=str(raw.get("product") or ""),
            capacity=int(raw.get("capacity") or 0),
            shift=str(raw.get("shift") or ""),
        )
        for raw in (payload.get("displayLines") or [])
    )
    known_lines = {line.code for line in lines}
    for display in display_lines:
        unknown_sources = [code for code in display.source_lines if code not in known_lines]
        if not display.source_lines or unknown_sources:
            raise CatalogError(
                f"展示线 {display.code} 的 sourceLines 非法：{', '.join(unknown_sources) or '为空'}")
    covered = {code for display in display_lines for code in display.source_lines}
    if display_lines and covered != known_lines:
        raise CatalogError(
            f"展示线覆盖的源产线与 lines 不一致：未覆盖 {sorted(known_lines - covered)}")
    return Catalog(
        version=int(payload.get("version") or 1),
        updated_at=str(payload.get("updatedAt") or ""),
        lines=tuple(lines),
        temperature_model=dict(payload.get("temperatureModel") or {}),
        safety_event_devices=safety_events,
        display_lines=display_lines,
    )


def load_catalog(path: str | os.PathLike[str] | None = None) -> Catalog:
    """读取清单。未指定路径时按 ``SIM_CATALOG_PATH``、仓库默认位置依次查找。"""
    explicit = path or os.getenv("SIM_CATALOG_PATH")
    candidate = Path(explicit) if explicit else default_catalog_path()
    if candidate is None or not Path(candidate).is_file():
        raise CatalogError(
            "找不到设备清单 device-catalog.json。"
            "请设置 SIM_CATALOG_PATH，或在仓库根目录下运行模拟器。"
        )
    with open(candidate, encoding="utf-8") as handle:
        return parse_catalog(json.load(handle))
