"""指标生成与温度模型测试。

其中两个测试是**契约测试**，保护前端展示逻辑：

1. 每种工序设备的第一个指标键不能变（前端取 ``Object.entries(metrics)[0]`` 作为"关键参数"）；
2. ``SAFETY_PLC`` 必须包含安全页/产线页读取的字段。
"""
from __future__ import annotations

import math
import random

import pytest

from simulator.metrics import (
    MODE_MOTION_FACTOR,
    ProcessContext,
    SafetyContext,
    ThermalModel,
    motion_factor,
    process_metrics,
    safety_metrics,
)
from simulator.state import SAFETY_EVENTS

FIRST_METRIC_KEY = {
    "CONVEYOR": "speed",
    "MOTOR": "temperature",
    "FEEDER": "speed",
    "VISION": "passRate",
    "ROBOT": "cycleTime",
    "WEIGH": "weight",
    "SORTER": "cycleTime",
    "PACKER": "productCount",
    "PALLETIZER": "productCount",
}

PLC_CONTRACT_KEYS = ("mode", "safetyEvent", "priority", "interlockActive", "mainPower", "upsActive",
                     "stateSaved", "manualResetRequired", "alarmHorn", "fireExhaust", "sprinkler",
                     "speedLimit", "jogOnly", "processInterlockBypass", "manualNextDevice",
                     "processGate", "humanProtectionBypassable", "cause", "manualCycleCount",
                     "lastCommand", "lastCommandReason")


def process_context(**overrides) -> ProcessContext:
    base = dict(device_type="MOTOR", line_index=0, running=True, elapsed=3.0,
                temperature_c=61.5, product_count=120, rng=random.Random(20261015))
    base.update(overrides)
    return ProcessContext(**base)


def safety_context(**overrides) -> SafetyContext:
    base = dict(device_type="SAFETY_PLC", line_index=0, event=None, mode="AUTO", priority="P4",
                interlock=False, main_power=True, ups_active=False, state_saved=False,
                manual_reset_required=False, rcd_tripped=False, alarm_horn=False,
                fire_exhaust=False, sprinkler=False, cause="安全系统正常",
                manual_next_device="FEEDER_001")
    base.update(overrides)
    return SafetyContext(**base)


@pytest.mark.parametrize("device_type,expected", FIRST_METRIC_KEY.items())
def test_first_metric_key_is_stable_for_every_device_type(device_type, expected):
    metrics = process_metrics(process_context(device_type=device_type))
    assert next(iter(metrics)) == expected


def test_new_metrics_are_appended_not_prepended():
    metrics = process_metrics(process_context(device_type="MOTOR", overheat_active=True, jog_remaining_ms=1500))
    keys = list(metrics)
    assert keys[0] == "temperature"
    assert keys.index("overheatActive") > keys.index("temperature")
    assert keys.index("jogRemainingMs") > keys.index("temperature")
    assert metrics["overheatActive"] is True
    assert metrics["jogRemainingMs"] == 1500


def test_conveyor_reports_zero_speed_when_stopped():
    running = process_metrics(process_context(device_type="CONVEYOR", running=True))
    stopped = process_metrics(process_context(device_type="CONVEYOR", running=False))
    assert running["speed"] > 0
    assert stopped["speed"] == 0
    assert stopped["productCount"] == running["productCount"]


def test_motor_reports_zero_electrical_values_when_stopped():
    stopped = process_metrics(process_context(device_type="MOTOR", running=False))
    assert stopped["current"] == 0
    assert stopped["speed"] == 0
    assert stopped["power"] == 0
    assert stopped["temperature"] == 61.5


def test_limit_factor_scales_motion_metrics():
    full = process_metrics(process_context(device_type="CONVEYOR", limit_factor=1.0))
    limited = process_metrics(process_context(device_type="CONVEYOR", limit_factor=0.08))
    assert limited["speed"] == pytest.approx(full["speed"] * 0.08, abs=5e-3)


def test_unknown_device_type_still_reports_something():
    metrics = process_metrics(process_context(device_type="UNKNOWN", running=True))
    assert metrics == {"detected": True}


def test_motion_factor_matches_documented_mode_limits():
    assert motion_factor("AUTO") == 1.0
    assert motion_factor("MANUAL") == 0.08
    assert motion_factor("MAINTENANCE") == 0.20
    assert MODE_MOTION_FACTOR["MANUAL"] == 0.08


def test_plc_metrics_keep_the_frontend_contract_keys():
    metrics = safety_metrics(safety_context())
    for key in PLC_CONTRACT_KEYS:
        assert key in metrics, f"SAFETY_PLC 缺少前端读取的字段 {key}"
    assert metrics["safetyEvent"] == "NONE"
    assert metrics["manualNextDevice"] == "FEEDER_001"


def test_plc_metrics_reflect_an_active_interlock():
    metrics = safety_metrics(safety_context(event="FIRE", priority="P1", interlock=True, main_power=False,
                                            alarm_horn=True, fire_exhaust=True, sprinkler=True,
                                            manual_reset_required=True, cause="火灾联锁",
                                            manual_cycle_count=2, last_command="FIRE",
                                            last_command_reason="已触发火灾联锁"))
    assert metrics["safetyEvent"] == "FIRE"
    assert metrics["interlockActive"] is True
    assert metrics["mainPower"] is False
    assert metrics["sprinkler"] is True
    assert metrics["manualCycleCount"] == 2
    assert metrics["lastCommand"] == "FIRE"


def test_power_monitor_voltage_follows_the_active_event():
    assert safety_metrics(safety_context(device_type="POWER_MONITOR"))["voltage"] == 380
    assert safety_metrics(safety_context(device_type="POWER_MONITOR", event="VOLTAGE_SAG"))["voltage"] == 152
    assert safety_metrics(safety_context(device_type="POWER_MONITOR", event="POWER_LOSS"))["voltage"] == 0


def test_leakage_device_reports_trip_state():
    idle = safety_metrics(safety_context(device_type="LEAKAGE"))
    tripped = safety_metrics(safety_context(device_type="LEAKAGE", event="LEAKAGE", rcd_tripped=True))
    assert idle["leakageCurrent"] < idle["tripThreshold"]
    assert tripped["leakageCurrent"] > tripped["tripThreshold"]
    assert tripped["rcdTripped"] is True


def test_smoke_detector_crosses_its_threshold_only_on_fire():
    assert safety_metrics(safety_context(device_type="SMOKE"))["smoke"] == 3
    assert safety_metrics(safety_context(device_type="SMOKE", event="FIRE"))["smoke"] == 82


def test_every_catalog_device_and_event_produces_metrics(catalog):
    """清单里的每一种设备、每一类安全事件都必须能生成指标，避免新增设备时静默失效。"""
    for line in catalog.lines:
        for device in line.safety_devices:
            for event in [None, *SAFETY_EVENTS]:
                metrics = safety_metrics(safety_context(
                    device_type=device.type, event=event,
                    interlock=event is not None, priority="P2" if event else "P4"))
                assert isinstance(metrics, dict) and metrics, f"{device.type}/{event} 没有指标"


def test_thermal_model_reads_catalog_overrides():
    model = ThermalModel.from_catalog({"baseCelsius": 40, "highTemperatureAlarmCelsius": "80",
                                       "overheatRampSeconds": "bad"})
    assert model.base_celsius == 40.0
    assert model.high_temperature_alarm_celsius == 80.0
    assert model.overheat_ramp_seconds == 8.0


def test_overheat_ramp_crosses_the_alarm_threshold_on_every_line(catalog):
    """OVERHEAT 是为了让"电机高温告警"可复现：三条产线在最不利相位和噪声下都要跨过阈值。"""
    model = ThermalModel.from_catalog(catalog.temperature_model)
    for line_index in range(3):
        worst_phase_elapsed = 13 * (3 * math.pi / 2 - line_index)  # sin 取 -1
        hot = model.line_temperature_c(line_index, elapsed=worst_phase_elapsed, noise=-0.7,
                                       overheat_active=True, overheat_elapsed=model.overheat_ramp_seconds)
        assert model.reaches_high_temperature_alarm(hot), f"LINE_{line_index + 1} 过热时未跨过阈值"


def test_normal_operation_stays_below_the_alarm_threshold(catalog):
    model = ThermalModel.from_catalog(catalog.temperature_model)
    for line_index in range(3):
        peak_elapsed = 13 * (math.pi / 2 - line_index) + 26 * math.pi  # sin 取 +1
        normal = model.line_temperature_c(line_index, elapsed=peak_elapsed, noise=0.7)
        assert not model.reaches_high_temperature_alarm(normal)


def test_fault_heat_applies_only_to_the_faulted_device():
    model = ThermalModel()
    assert model.device_temperature_c(60.0, faulted=False) == 60.0
    assert model.device_temperature_c(60.0, faulted=True) == 60.0 + model.fault_offset_celsius
