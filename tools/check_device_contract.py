"""校验设备清单、模型映射与协议点位在仓库各处的一致性。

一致性有多个副本，任何一份漂移都会造成静默故障：

1. ``catalog/device-catalog.json``      —— 权威定义，模拟器读取
2. ``database/seed.sql``                —— 设备台账种子数据
3. ``apps/web/src/stores/factory.ts``   —— 前端产线过滤、显示名与指标中文名
4. ``catalog/model-mapping.json``       —— GLB 模型资产码 ↔ 遥测设备码
5. ``catalog/protocol-mapping.json``    —— Modbus 寄存器 / OPC UA 节点映射
6. ``models/gltf/factory_line_scene.glb`` —— 交付模型里的 extras.deviceCode 与动画轨道

典型故障：只在模拟器里新增一种设备类型，前端 ``belongsToConfiguredLine`` 会把它
过滤掉；或者模型换了资产码，协议配置仍按旧名字取点位，页面看不到设备但不报错。

用法：

    python tools/check_device_contract.py

退出码 0 表示一致，1 表示存在不一致。
"""
from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "services" / "device-simulator"))
sys.path.insert(0, str(REPO_ROOT / "services" / "protocol-gateway"))

from simulator.catalog import Catalog, load_catalog  # noqa: E402
from simulator.metrics import ProcessContext, SafetyContext, process_metrics, safety_metrics  # noqa: E402
from simulator.state import SAFETY_EVENTS  # noqa: E402

SEED_FILE = REPO_ROOT / "database" / "seed.sql"
FRONTEND_STORE = REPO_ROOT / "apps" / "web" / "src" / "stores" / "factory.ts"
FRONTEND_MODEL_MOTION = REPO_ROOT / "apps" / "web" / "src" / "components" / "modelMotion.ts"
MODEL_MAPPING_FILE = REPO_ROOT / "catalog" / "model-mapping.json"
PROTOCOL_MAPPING_FILE = REPO_ROOT / "catalog" / "protocol-mapping.json"

SEED_ROW = re.compile(
    r"\(\s*'(?P<code>[A-Z0-9_]+)'\s*,\s*'(?P<name>[^']*)'\s*,\s*'(?P<type>[A-Z0-9_]+)'\s*,\s*'(?P<line>LINE_\d+)'")
FRONTEND_LINE_TYPES = re.compile(r"(LINE_\d+)\s*:\s*\[([^\]]*)\]")
FRONTEND_SAFETY_TYPES = re.compile(r"safetyEquipmentTypes\s*=\s*\[([^\]]*)\]")
FRONTEND_DISPLAY_LINES = re.compile(
    r"\{ code: '(?P<code>LINE_\d+)', sourceLines: \[(?P<sources>[^\]]*)\][^}]*?name: '(?P<name>[^']*)'")
FRONTEND_METRIC_NAMES = re.compile(r"export const metricName = \(key: string\) => \(\{([^}]*)\}\[key\]")
FRONTEND_MODEL_ALIASES = re.compile(r"MODEL_DEVICE_ALIASES[^{]*\{([^}]*)\}")
FRONTEND_DEVICE_NAMES = re.compile(r"deviceDisplayNames[^=]*=\s*\{([^}]*)\}")
KEY_VALUE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\s*:\s*'([^']*)'")


class Report:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.checks = 0

    def check(self, condition: bool, message: str) -> None:
        self.checks += 1
        if condition:
            print(f"  [OK]   {message}")
        else:
            print(f"  [FAIL] {message}")
            self.failures.append(message)

    def equal(self, actual, expected, message: str) -> None:
        self.check(actual == expected, f"{message}（清单 {expected} / 实际 {actual}）")


def _strings(raw: str) -> list[str]:
    return re.findall(r"'([^']+)'", raw)


def load_seed_devices() -> list[dict[str, str]]:
    text = SEED_FILE.read_text(encoding="utf-8")
    return [match.groupdict() for match in SEED_ROW.finditer(text)]


def load_frontend_sources() -> tuple[dict[str, list[str]], list[str], set[str]]:
    text = FRONTEND_STORE.read_text(encoding="utf-8")
    line_types = {code: _strings(body) for code, body in FRONTEND_LINE_TYPES.findall(text)}
    safety_match = FRONTEND_SAFETY_TYPES.search(text)
    safety_types = _strings(safety_match.group(1)) if safety_match else []
    metric_match = FRONTEND_METRIC_NAMES.search(text)
    metric_names = set(re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*:", metric_match.group(1))) if metric_match else set()
    return line_types, safety_types, metric_names


def load_frontend_display_lines() -> list[dict[str, object]]:
    """前端 `lines` 数组：展示线 -> 源产线。单线收敛后 LINE_001 + LINE_002 合并展示。"""
    text = FRONTEND_STORE.read_text(encoding="utf-8")
    return [{"code": match.group("code"),
             "sources": _strings(match.group("sources")),
             "name": match.group("name")}
            for match in FRONTEND_DISPLAY_LINES.finditer(text)]


def load_frontend_model_aliases() -> dict[str, str]:
    text = FRONTEND_MODEL_MOTION.read_text(encoding="utf-8")
    match = FRONTEND_MODEL_ALIASES.search(text)
    return dict(KEY_VALUE.findall(match.group(1))) if match else {}


def load_frontend_device_names() -> dict[str, str]:
    """前端 deviceDisplayNames：模型资产码/设备码 -> 页面显示名。"""
    text = FRONTEND_STORE.read_text(encoding="utf-8")
    match = FRONTEND_DEVICE_NAMES.search(text)
    return dict(KEY_VALUE.findall(match.group(1))) if match else {}


def read_glb_json(path: Path) -> dict:
    data = path.read_bytes()
    magic, _, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError(f"{path} 不是 GLB 文件")
    offset = 12
    while offset < length:
        chunk_length, chunk_type = struct.unpack_from("<II", data, offset)
        chunk = data[offset + 8:offset + 8 + chunk_length]
        if chunk_type == 0x4E4F534A:
            return json.loads(chunk.decode("utf-8"))
        offset += 8 + chunk_length
    raise ValueError(f"{path} 缺少 JSON chunk")


def glb_scene_assets(gltf: dict) -> tuple[list[str], dict[str, set[str]]]:
    """返回 (场景根节点资产码, 动画轨道名 -> 所属资产码集合)。"""
    nodes = gltf.get("nodes", [])
    parent: dict[int, int] = {}
    for index, node in enumerate(nodes):
        for child in node.get("children", []):
            parent[child] = index

    def owner(index: int) -> str:
        current: int | None = index
        while current is not None:
            code = (nodes[current].get("extras") or {}).get("deviceCode")
            if code:
                return str(code)
            current = parent.get(current)
        return ""

    root_codes = []
    for scene in gltf.get("scenes", []):
        for index in scene.get("nodes", []):
            code = (nodes[index].get("extras") or {}).get("deviceCode")
            if code:
                root_codes.append(str(code))

    tracks: dict[str, set[str]] = {}
    for animation in gltf.get("animations", []):
        for channel in animation.get("channels", []):
            node_index = channel.get("target", {}).get("node")
            if node_index is None:
                continue
            name = str(nodes[node_index].get("name") or "")
            tracks.setdefault(name, set()).add(owner(node_index))
    return root_codes, tracks


def catalog_device_index(catalog: Catalog) -> dict[str, object]:
    devices = {}
    for line in catalog.lines:
        for device in (*line.devices, *line.safety_devices):
            devices[device.code] = device
    return devices


def simulator_metric_keys(catalog: Catalog) -> set[str]:
    """按清单里的设备类型实际生成一次指标，收集用到的键名。"""
    keys: set[str] = set()
    device_types = sorted({device.type for line in catalog.lines for device in line.devices})
    for device_type in device_types:
        context = ProcessContext(device_type=device_type, line_index=1, running=True, elapsed=4.0,
                                 temperature_c=60.0, product_count=10, overheat_active=True,
                                 jog_remaining_ms=1000)
        keys.update(process_metrics(context))
    for event in [None, *SAFETY_EVENTS]:
        for device in catalog.lines[0].safety_devices:
            keys.update(safety_metrics(SafetyContext(
                device_type=device.type, line_index=0, event=event, mode="AUTO", priority="P4",
                interlock=event is not None, main_power=True, ups_active=False, state_saved=False,
                manual_reset_required=False, rcd_tripped=False, alarm_horn=False, fire_exhaust=False,
                sprinkler=False, cause="", manual_next_device="FEEDER_001")))
    keys.update(("mode", "faultSource", "lineInterlocked"))
    return keys


def main() -> int:
    report = Report()
    catalog = load_catalog()
    seed_devices = load_seed_devices()
    line_types, safety_types, metric_names = load_frontend_sources()

    print("== 产线与工序设备 ==")
    for line in catalog.lines:
        seed_rows = [row for row in seed_devices if row["line"] == line.code]
        # seed.sql 的行顺序就是 id 顺序，而前端"生产工序联动"按 id 顺序展示，
        # 所以这里比较有序列表而不是集合。
        report.equal([row["code"] for row in seed_rows], list(line.process_codes),
                     f"{line.code} seed.sql 工序设备编号与顺序和清单一致")
        report.equal([row["type"] for row in seed_rows], [device.type for device in line.devices],
                     f"{line.code} seed.sql 工序设备类型与顺序和清单一致")
        report.equal(line_types.get(line.code), [device.type for device in line.devices],
                     f"{line.code} 前端 lineEquipmentTypes 与清单一致")

    report.equal(len(seed_devices), catalog.process_device_count,
                 "seed.sql 工序设备总数与清单一致")
    report.equal(sorted(line_types), sorted(catalog.line_codes),
                 "前端产线编号与清单一致")

    print("== 安全设备 ==")
    catalog_safety_types = [device.type for device in catalog.lines[0].safety_devices]
    report.equal(safety_types, catalog_safety_types, "前端 safetyEquipmentTypes 与清单一致")
    report.check(not any(row["type"] in catalog_safety_types for row in seed_devices),
                 "安全设备不写入 seed.sql（由后端按遥测自动登记）")

    print("== 展示线（前端把多条源线合并成一条）==")
    frontend_display = load_frontend_display_lines()
    report.equal([item["code"] for item in frontend_display], [line.code for line in catalog.display_lines],
                 "前端 lines 与清单 displayLines 的产线编号一致")
    for catalog_line, frontend_line in zip(catalog.display_lines, frontend_display):
        report.equal(list(frontend_line["sources"]), list(catalog_line.source_lines),
                     f"{catalog_line.code} 展示线的源产线与清单一致")
        report.equal(frontend_line["name"], catalog_line.name,
                     f"{catalog_line.code} 展示线名称与清单一致")

    print("== 安全事件 ==")
    missing_frontend_events = [event for event in catalog.safety_event_devices if event not in SAFETY_EVENTS]
    report.equal(missing_frontend_events, [], "清单与状态机的安全事件集合一致")
    for event, device_types in catalog.safety_event_devices.items():
        unknown = [item for item in device_types if item not in catalog_safety_types]
        report.equal(unknown, [], f"{event} 指向的传感器类型都在安全设备清单中")

    print("== 指标中文名 ==")
    metric_keys = simulator_metric_keys(catalog)
    missing_labels = sorted(key for key in metric_keys if key not in metric_names)
    report.equal(missing_labels, [], "模拟器产出的每个指标键都能在前端 metricName 中找到中文名")

    print("== 模型资产映射 ==")
    model = json.loads(MODEL_MAPPING_FILE.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_MAPPING_FILE.read_text(encoding="utf-8"))
    model_file = REPO_ROOT / model["model"]["file"]
    report.check(model_file.is_file(), f"模型文件存在：{model['model']['file']}")
    model_devices = model.get("devices", [])
    model_by_code = {device["modelCode"]: device for device in model_devices}
    if model_file.is_file():
        gltf = read_glb_json(model_file)
        roots, tracks = glb_scene_assets(gltf)
        report.equal(sorted(roots), sorted(model_by_code),
                     "GLB 场景根节点资产码与 model-mapping 一致")
        report.equal(len(tracks), model["model"]["animationTracks"],
                     "GLB 动画轨道数与 model-mapping 一致")
        for device in model_devices:
            declared = device.get("motionTracks", [])
            unknown = [name for name in declared if name not in tracks]
            report.equal(unknown, [], f"{device['modelCode']} 的动作轨道都存在于 GLB")
            wrong_owner = [name for name in declared if tracks.get(name) and device["modelCode"] not in tracks[name]]
            report.equal(wrong_owner, [], f"{device['modelCode']} 的动作轨道归属正确")
        aliases = model.get("trackAliases", [])
        uncovered = [name for name, owners in tracks.items()
                     if not any(owners) and not any(re.search(rule["pattern"], name) for rule in aliases)]
        report.equal(uncovered, [], "未挂设备的动画轨道都由 trackAliases 覆盖")

    report.check(model["model"]["lineCode"] in catalog.line_codes,
                 f"模型所属产线 {model['model']['lineCode']} 在清单中")
    device_index = catalog_device_index(catalog)
    for device in model_devices:
        spec = device_index.get(device["deviceCode"])
        report.check(spec is not None, f"{device['modelCode']} 映射的设备码 {device['deviceCode']} 在清单中")
        if spec is None:
            continue
        report.equal(device["deviceType"], spec.type, f"{device['modelCode']} 设备类型与清单一致")
        report.equal(device["deviceName"], spec.name, f"{device['modelCode']} 设备名称与清单一致")
        report.equal(device["lineCode"], spec.line_code, f"{device['modelCode']} 所属产线与清单一致")

    print("== 前端模型别名与显示名 ==")
    expected_aliases = {device["modelCode"]: device["deviceCode"]
                        for device in model_devices if device["modelCode"] != device["deviceCode"]}
    report.equal(load_frontend_model_aliases(), expected_aliases,
                 "前端 MODEL_DEVICE_ALIASES 与模型映射一致")
    display_names = load_frontend_device_names()
    process_codes = [device.code for line in catalog.lines for device in line.devices]
    report.equal([code for code in process_codes if code not in display_names], [],
                 "前端 deviceDisplayNames 覆盖全部工序设备")
    for code in process_codes:
        if code in display_names:
            report.equal(display_names[code], device_index[code].name,
                         f"{code} 前端显示名与清单一致")

    print("== 协议点位映射 ==")
    protocol_devices = [device for adapter in protocol.get("adapters", [])
                        for device in adapter.get("devices", [])]
    seen_codes: set[str] = set()
    for device in protocol_devices:
        code = device["device_code"]
        report.check(code not in seen_codes, f"{code} 只出现在一个协议适配器中")
        seen_codes.add(code)
        spec = device_index.get(code)
        report.check(spec is not None, f"点位设备 {code} 在清单中")
        if spec is not None:
            report.equal(device.get("device_type"), spec.type, f"{code} 点位设备类型与清单一致")
            report.equal(device.get("device_name"), spec.name, f"{code} 点位设备名称与清单一致")
            report.equal(device.get("line_code"), spec.line_code, f"{code} 点位所属产线与清单一致")
        model_code = device.get("model_code")
        if model_code:
            report.check(model_code in model_by_code, f"{code} 的模型资产码 {model_code} 已登记")
            if model_code in model_by_code:
                report.equal(model_by_code[model_code]["deviceCode"], code,
                             f"{code} 与模型资产码 {model_code} 双向一致")
        unknown_metrics = [point["metric"] for point in device.get("points", [])
                           if point["metric"] not in metric_keys]
        report.equal(unknown_metrics, [], f"{code} 的点位指标都能由模拟器产出")

    report.equal([device["deviceCode"] for device in model_devices if device["deviceCode"] not in seen_codes], [],
                 "模型中的设备都在协议点位映射中有定义")

    from gateway.config import MappingConfig  # noqa: E402
    gateway_config = MappingConfig.load(PROTOCOL_MAPPING_FILE)
    parsed_devices = {device.device_code: device
                      for adapter in gateway_config.adapters for device in adapter.devices}
    report.equal(sorted(parsed_devices), sorted(seen_codes), "协议网关解析出的设备与配置一致")
    report.equal(parsed_devices.get("ROBOT_001").model_code if "ROBOT_001" in parsed_devices else None,
                 "PRESS_001", "协议网关能读到 model_code")

    print()
    if report.failures:
        print(f"校验失败：{len(report.failures)} / {report.checks} 项不一致")
        for item in report.failures:
            print(f"  - {item}")
        print("\n请同步修改 catalog/device-catalog.json、database/seed.sql、"
              "apps/web/src/stores/factory.ts、catalog/model-mapping.json 与 "
              "catalog/protocol-mapping.json 后再提交。")
        return 1
    print(f"校验通过：{report.checks} 项检查全部一致（清单版本 {catalog.version}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
