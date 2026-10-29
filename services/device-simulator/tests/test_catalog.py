"""设备清单测试：编号规则、工艺顺序、温度模型和错误处理。"""
from __future__ import annotations

import pytest

from simulator.catalog import CatalogError, default_catalog_path, device_code, load_catalog, parse_catalog
from simulator.metrics import ThermalModel
from simulator.state import SAFETY_EVENTS


def test_catalog_has_two_source_lines_with_six_process_devices_each(catalog):
    assert catalog.line_codes == ("LINE_001", "LINE_002")
    assert catalog.process_device_count == 12
    assert all(len(line.devices) == 6 for line in catalog.lines)
    assert all(len(line.safety_devices) == 10 for line in catalog.lines)
    assert catalog.telemetry_per_tick == 32


def test_device_codes_follow_the_line_suffix_rule(catalog):
    assert device_code("MOTOR", "LINE_001") == "MOTOR_001"
    assert catalog.line("LINE_001").devices[0].code == "FEEDER_001"
    assert "MOTOR_002" in catalog.line("LINE_002").process_codes
    assert "SAFETY_PLC_002" in catalog.line("LINE_002").safety_codes


def test_line_process_order_matches_the_frontend_configuration(catalog):
    assert catalog.line("LINE_001").process_codes == (
        "FEEDER_001", "CONVEYOR_001", "MOTOR_001", "VISION_001", "ROBOT_001", "PACKER_001")
    assert catalog.line("LINE_002").process_codes == (
        "FEEDER_002", "CONVEYOR_002", "MOTOR_002", "WEIGH_002", "SORTER_002", "PACKER_002")


def test_display_lines_merge_the_source_lines(catalog):
    """展示线把两条源线合并成一条；名称与前端的一致性由 tools/check_device_contract.py 校验。"""
    display = catalog.display_lines
    assert [line.code for line in display] == ["LINE_001"]
    assert display[0].source_lines == ("LINE_001", "LINE_002")
    assert set(display[0].source_lines) == set(catalog.line_codes)
    assert display[0].name.strip(), "展示线必须有名称"


def test_process_index_only_counts_process_devices(catalog):
    line = catalog.line("LINE_001")
    assert line.process_index("MOTOR_001") == 2
    assert line.process_index("SAFETY_PLC_001") == -1
    assert line.process_index("MOTOR_002") == -1


def test_lookup_helpers_behave_for_unknown_lines(catalog):
    assert catalog.line_or_none("LINE_999") is None
    with pytest.raises(KeyError):
        catalog.line("LINE_999")


def test_temperature_model_comes_from_the_catalog(catalog):
    model = ThermalModel.from_catalog(catalog.temperature_model)
    assert model.base_celsius == 54.0
    assert model.per_line_step_celsius == 4.0
    assert model.high_temperature_alarm_celsius == 75.0


def test_safety_event_device_mapping_covers_every_event(catalog):
    assert set(catalog.safety_event_devices) == set(SAFETY_EVENTS)
    for event, device_types in catalog.safety_event_devices.items():
        assert device_types, f"{event} 没有对应传感器"
        assert all(isinstance(item, str) for item in device_types)


def test_catalog_file_is_discoverable_from_the_package():
    found = default_catalog_path()
    assert found is not None and found.name == "device-catalog.json"


def test_load_catalog_rejects_a_missing_file(tmp_path):
    with pytest.raises(CatalogError):
        load_catalog(tmp_path / "missing.json")


def test_parse_catalog_rejects_incomplete_payloads():
    with pytest.raises(CatalogError):
        parse_catalog({"lines": []})
    with pytest.raises(CatalogError):
        parse_catalog({"lines": [{"code": "LINE_001"}]})
    with pytest.raises(CatalogError):
        parse_catalog([])
