"""校验设备清单在仓库各处的副本是否一致。

设备清单有三份副本，任何一份漂移都会造成静默故障：

1. ``catalog/device-catalog.json``      —— 权威定义，模拟器读取
2. ``database/seed.sql``                —— 设备台账种子数据
3. ``apps/web/src/stores/factory.ts``   —— 前端产线过滤与指标中文名

典型故障：只在模拟器里新增一种设备类型，前端 ``belongsToConfiguredLine`` 会把它
过滤掉，产线页和孪生页看不到它，只有设备管理页能看到，而且不会报错。

用法：

    python tools/check_device_contract.py

退出码 0 表示一致，1 表示存在不一致。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "services" / "device-simulator"))

from simulator.catalog import Catalog, load_catalog  # noqa: E402
from simulator.metrics import ProcessContext, SafetyContext, process_metrics, safety_metrics  # noqa: E402
from simulator.state import SAFETY_EVENTS  # noqa: E402

SEED_FILE = REPO_ROOT / "database" / "seed.sql"
FRONTEND_STORE = REPO_ROOT / "apps" / "web" / "src" / "stores" / "factory.ts"

SEED_ROW = re.compile(
    r"\(\s*'(?P<code>[A-Z0-9_]+)'\s*,\s*'(?P<name>[^']*)'\s*,\s*'(?P<type>[A-Z0-9_]+)'\s*,\s*'(?P<line>LINE_\d+)'")
FRONTEND_LINE_TYPES = re.compile(r"(LINE_\d+)\s*:\s*\[([^\]]*)\]")
FRONTEND_SAFETY_TYPES = re.compile(r"safetyEquipmentTypes\s*=\s*\[([^\]]*)\]")
FRONTEND_DISPLAY_LINES = re.compile(
    r"\{ code: '(?P<code>LINE_\d+)', sourceLines: \[(?P<sources>[^\]]*)\][^}]*?name: '(?P<name>[^']*)'")
FRONTEND_METRIC_NAMES = re.compile(r"export const metricName = \(key: string\) => \(\{([^}]*)\}\[key\]")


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
    missing_labels = sorted(key for key in simulator_metric_keys(catalog) if key not in metric_names)
    report.equal(missing_labels, [], "模拟器产出的每个指标键都能在前端 metricName 中找到中文名")

    print()
    if report.failures:
        print(f"校验失败：{len(report.failures)} / {report.checks} 项不一致")
        for item in report.failures:
            print(f"  - {item}")
        print("\n请同步修改 catalog/device-catalog.json、database/seed.sql 与 "
              "apps/web/src/stores/factory.ts 后再提交。")
        return 1
    print(f"校验通过：{report.checks} 项检查全部一致（清单版本 {catalog.version}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
