"""遥测批次测试：主题格式、字段契约、状态映射、产量累加、过热与瞬时点动。"""
from __future__ import annotations

import random

import pytest

from simulator.engine import build_telemetry_batch
from simulator.state import (
    MODE_MAINTENANCE,
    MODE_MANUAL,
    STATUS_ALARM,
    STATUS_FAULT,
    STATUS_INTERLOCK,
    STATUS_RUNNING,
    STATUS_STOPPED,
    apply_command,
    new_line_state,
)

NOW = 1000.0


def test_batch_covers_every_device_of_the_enabled_line(run_batch, make_states):
    states = make_states(("LINE_001",))
    batch = run_batch(states)
    assert len(batch) == 16
    topics = {item.topic for item in batch}
    assert "factory/LINE_001/FEEDER_001/telemetry" in topics
    assert "factory/LINE_001/MOTOR_001/telemetry" in topics
    assert "factory/LINE_001/SAFETY_PLC_001/telemetry" in topics
    assert all(item.topic.startswith("factory/LINE_001/") for item in batch)


def test_batch_can_be_limited_to_selected_lines(run_batch, make_states):
    states = make_states(("LINE_001", "LINE_002"))
    batch = run_batch(states, lines=("LINE_002",))
    assert {item.topic.split("/")[1] for item in batch} == {"LINE_002"}
    assert len(batch) == 16


def test_line_index_does_not_depend_on_which_lines_are_enabled(run_batch, make_states):
    """只跑 LINE_002 时，它的指标要和两条源线全跑时一致。"""
    all_states = make_states(("LINE_001", "LINE_002"))
    only_states = make_states(("LINE_001", "LINE_002"))
    full = run_batch(all_states)
    single = run_batch(only_states, lines=("LINE_002",))
    full_motor = next(item.payload for item in full if item.topic.endswith("/MOTOR_002/telemetry"))
    single_motor = next(item.payload for item in single if item.topic.endswith("/MOTOR_002/telemetry"))
    full_conveyor = next(item.payload for item in full if item.topic.endswith("/CONVEYOR_002/telemetry"))
    single_conveyor = next(item.payload for item in single if item.topic.endswith("/CONVEYOR_002/telemetry"))
    # cycleTime 完全由产线序号决定，是"序号没变"的精确证据
    assert full_conveyor["metrics"]["cycleTime"] == single_conveyor["metrics"]["cycleTime"]
    assert full_motor["metrics"]["temperature"] == pytest.approx(single_motor["metrics"]["temperature"], abs=1.5)


def test_telemetry_payload_keeps_the_frontend_contract(run_batch, make_states, payload_for):
    states = make_states(("LINE_001",))
    payload = payload_for(run_batch(states), "MOTOR_001")
    assert set(payload) == {"deviceCode", "deviceName", "deviceType", "lineCode", "status", "metrics", "timestamp"}
    assert payload["deviceCode"] == "MOTOR_001"
    assert payload["deviceName"] == "压印驱动电机"
    assert payload["deviceType"] == "MOTOR"
    assert payload["lineCode"] == "LINE_001"
    assert payload["timestamp"] == "2026-10-15T02:00:00+00:00"


def test_running_line_reports_live_metrics(run_batch, make_states, payload_for):
    states = make_states(("LINE_001",))
    batch = run_batch(states)
    motor = payload_for(batch, "MOTOR_001")
    conveyor = payload_for(batch, "CONVEYOR_001")
    assert motor["status"] == STATUS_RUNNING
    assert motor["metrics"]["temperature"] > 0
    assert motor["metrics"]["speed"] > 0
    assert motor["metrics"]["mode"] == "AUTO"
    assert motor["metrics"]["faultSource"] is False
    assert motor["metrics"]["lineInterlocked"] is False
    assert conveyor["metrics"]["speed"] > 0
    assert isinstance(conveyor["metrics"]["productCount"], int)


def test_production_accumulates_only_while_running(run_batch, make_states, payload_for, line_001):
    states = make_states(("LINE_001",))
    running = payload_for(run_batch(states, dt=2.0), "CONVEYOR_001")["metrics"]["productCount"]
    assert running == int(2.0 * line_001.production_rate_per_second)

    apply_command(line_001, states["LINE_001"], "CONVEYOR_001", "STOP", now=NOW)
    stopped = payload_for(run_batch(states, now=NOW + 2, dt=2.0), "CONVEYOR_001")["metrics"]["productCount"]
    assert stopped == running


def test_stopped_line_reports_stopped_devices(run_batch, make_states, payload_for, line_001):
    states = make_states(("LINE_001",))
    apply_command(line_001, states["LINE_001"], "CONVEYOR_001", "STOP", now=NOW)
    batch = run_batch(states)
    assert payload_for(batch, "CONVEYOR_001")["status"] == STATUS_STOPPED
    assert payload_for(batch, "CONVEYOR_001")["metrics"]["speed"] == 0
    assert payload_for(batch, "MOTOR_001")["status"] == STATUS_STOPPED
    assert payload_for(batch, "MOTOR_001")["metrics"]["current"] == 0


def test_run_clock_freezes_at_stop_and_resumes_from_the_same_position(run_batch, make_states, payload_for, line_001):
    states = make_states()
    state = states["LINE_001"]

    def clock_at(now, dt):
        return payload_for(run_batch(states, now=now, dt=dt), "CONVEYOR_001")["metrics"]["runSeconds"]

    assert clock_at(NOW, 0) == 0
    assert clock_at(NOW + 80, 80) == 80
    apply_command(line_001, state, "CONVEYOR_001", "STOP", now=NOW + 80.4)
    assert clock_at(NOW + 81, 1) == 80.4
    assert clock_at(NOW + 90, 9) == 80.4
    apply_command(line_001, state, "CONVEYOR_001", "START", now=NOW + 90.6)
    assert clock_at(NOW + 91, 1) == 80.8
    apply_command(line_001, state, "CONVEYOR_001", "FIRE", now=NOW + 91.2)
    assert clock_at(NOW + 92, 1) == 81


def test_faulted_device_is_marked_and_peers_stop(run_batch, make_states, payload_for, line_001):
    states = make_states(("LINE_001",))
    apply_command(line_001, states["LINE_001"], "MOTOR_001", "INJECT_FAULT", now=NOW)
    batch = run_batch(states)
    faulted = payload_for(batch, "MOTOR_001")
    peer = payload_for(batch, "CONVEYOR_001")
    assert faulted["status"] == STATUS_FAULT
    assert faulted["metrics"]["faultSource"] is True
    # 单机故障让同伴停机，但那是"故障停机"，不是安全联锁
    assert peer["status"] == STATUS_STOPPED
    assert peer["metrics"]["lineInterlocked"] is True


def test_safety_event_marks_sensors_plc_and_process_devices(run_batch, make_states, payload_for, line_001):
    states = make_states(("LINE_001",))
    apply_command(line_001, states["LINE_001"], "CONVEYOR_001", "FIRE", now=NOW)
    batch = run_batch(states)
    assert payload_for(batch, "SMOKE_001")["status"] == STATUS_ALARM
    assert payload_for(batch, "HEAT_001")["status"] == STATUS_ALARM
    assert payload_for(batch, "GAS_001")["status"] == STATUS_ALARM
    assert payload_for(batch, "LIGHT_CURTAIN_001")["status"] == STATUS_RUNNING
    assert payload_for(batch, "SAFETY_PLC_001")["status"] == STATUS_INTERLOCK
    assert payload_for(batch, "SAFETY_PLC_001")["metrics"]["safetyEvent"] == "FIRE"
    assert payload_for(batch, "CONVEYOR_001")["status"] == STATUS_INTERLOCK


def test_manual_mode_limits_speed_and_output(run_batch, make_states, payload_for, line_001):
    states = make_states(("LINE_001",))
    state = states["LINE_001"]
    apply_command(line_001, state, "CONVEYOR_001", "MODE_MANUAL", now=NOW)
    apply_command(line_001, state, "FEEDER_001", "JOG", now=NOW, duration_ms=5000)
    batch = run_batch(states, now=NOW + 1, dt=1.0)
    feeder = payload_for(batch, "FEEDER_001")
    assert feeder["status"] == STATUS_RUNNING
    assert feeder["metrics"]["speed"] == pytest.approx(28 * 0.08, abs=0.2)
    assert payload_for(batch, "CONVEYOR_001")["status"] == STATUS_STOPPED


def test_jog_reports_remaining_time_and_ends_by_itself(run_batch, make_states, payload_for, line_001):
    states = make_states(("LINE_001",))
    state = states["LINE_001"]
    apply_command(line_001, state, "CONVEYOR_001", "MODE_MAINTENANCE", now=NOW)
    apply_command(line_001, state, "PACKER_001", "JOG", now=NOW, duration_ms=2000)

    during = payload_for(run_batch(states, now=NOW + 0.5), "PACKER_001")
    assert during["status"] == STATUS_RUNNING
    assert during["metrics"]["jogRemainingMs"] == 1500
    assert payload_for(run_batch(states, now=NOW + 0.5), "ROBOT_001")["status"] == STATUS_STOPPED

    after = payload_for(run_batch(states, now=NOW + 3.0), "PACKER_001")
    assert after["status"] == STATUS_STOPPED
    assert "jogRemainingMs" not in after["metrics"]
    assert state.jog_device is None


def test_overheat_ramp_crosses_the_backend_alarm_threshold(run_batch, make_states, payload_for, line_001):
    """模拟过热必须在几秒内稳定跨过后端 75 ℃ 的高温告警阈值。"""
    states = make_states(("LINE_001",))
    state = states["LINE_001"]
    apply_command(line_001, state, "MOTOR_001", "OVERHEAT", now=NOW)

    early = payload_for(run_batch(states, now=NOW + 1, dt=1.0), "MOTOR_001")["metrics"]
    assert early["overheatActive"] is True
    assert early["temperature"] < 75

    cross = None
    for second in range(2, 10):
        metrics = payload_for(run_batch(states, now=NOW + second, dt=1.0), "MOTOR_001")["metrics"]
        if metrics["temperature"] >= 75:
            cross = second
            break
    assert cross is not None, "过热之后温度未能跨过 75 ℃"
    assert cross <= 9

    apply_command(line_001, state, "MOTOR_001", "COOL_DOWN", now=NOW + 10)
    cooled = payload_for(run_batch(states, now=NOW + 11, dt=1.0), "MOTOR_001")["metrics"]
    assert cooled["overheatActive"] is False
    assert cooled["temperature"] < 75


def test_batches_are_reproducible_with_a_fixed_seed(catalog, make_states):
    def snapshot():
        states = make_states(("LINE_001", "LINE_002"))
        return build_telemetry_batch(catalog=catalog, states=states, now=NOW, dt=1.0, elapsed=5.0,
                                     rng=random.Random(20261015), timestamp="2026-10-15T02:00:00+00:00")

    first = [(item.topic, item.payload["metrics"]) for item in snapshot()]
    second = [(item.topic, item.payload["metrics"]) for item in snapshot()]
    assert first == second


def test_new_line_state_seeds_product_count_by_line_order(catalog):
    first = new_line_state(catalog.line("LINE_001"), index=0)
    second = new_line_state(catalog.line("LINE_002"), index=1)
    assert (first.product_count, second.product_count) == (0.0, 180.0)
