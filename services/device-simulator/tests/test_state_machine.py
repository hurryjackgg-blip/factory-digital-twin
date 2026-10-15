"""产线状态机测试。

覆盖评审中发现的缺陷：

- 点动必须是瞬时动作，到点自动结束（旧版本会一直转下去）；
- 手动模式走完全部工序后要回到首道工序（旧版本会卡死，无法继续点动）；
- ``RESET`` 的"整线复位"语义不再依赖 ``CONVEYOR_`` 前缀这种隐式约定；
- 每条指令都有明确回执，被拒绝时必须给出原因。
"""
from __future__ import annotations

import pytest

from simulator.state import (
    CODE_FAULT_PRESENT,
    CODE_INTERLOCK_ACTIVE,
    CODE_MANUAL_ORDER_VIOLATION,
    CODE_MODE_NOT_ALLOWED,
    CODE_NOOP,
    CODE_NO_SAFETY_EVENT,
    CODE_NOT_A_PROCESS_DEVICE,
    CODE_RESET_REQUIRED,
    CODE_UNKNOWN_COMMAND,
    CODE_UNKNOWN_DEVICE,
    MODE_AUTO,
    MODE_MAINTENANCE,
    MODE_MANUAL,
    SAFETY_EVENTS,
    apply_command,
    expire_jog,
    is_auto_running,
    jog_remaining_ms,
    new_line_state,
)

NOW = 1000.0


def cmd(line, state, device_code, command, *, now=NOW, duration_ms=None):
    return apply_command(line, state, device_code, command, now=now, duration_ms=duration_ms)


@pytest.fixture
def state(line_001):
    return new_line_state(line_001, index=0)


# --------------------------------------------------------------- 启动与停止

def test_start_requires_auto_mode(line_001, state):
    assert cmd(line_001, state, "CONVEYOR_001", "MODE_MANUAL").accepted is True
    outcome = cmd(line_001, state, "CONVEYOR_001", "START")
    assert outcome.accepted is False
    assert outcome.code == CODE_MODE_NOT_ALLOWED
    assert "手动模式" in outcome.reason
    assert state.running is False


def test_stop_then_start_round_trip(line_001, state):
    assert cmd(line_001, state, "CONVEYOR_001", "STOP").accepted is True
    assert state.running is False
    accepted = cmd(line_001, state, "CONVEYOR_001", "START")
    assert accepted.accepted is True
    assert state.running is True
    assert is_auto_running(state) is True


def test_start_is_blocked_while_a_device_fault_is_open(line_001, state):
    cmd(line_001, state, "MOTOR_001", "INJECT_FAULT")
    outcome = cmd(line_001, state, "CONVEYOR_001", "START")
    assert outcome.accepted is False
    assert outcome.code == CODE_FAULT_PRESENT
    assert "MOTOR_001" in outcome.reason
    cmd(line_001, state, "CONVEYOR_001", "RESET")
    assert cmd(line_001, state, "CONVEYOR_001", "START").accepted is True


def test_start_is_blocked_by_active_safety_interlock(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "FIRE")
    outcome = cmd(line_001, state, "CONVEYOR_001", "START")
    assert outcome.accepted is False
    assert outcome.code == CODE_INTERLOCK_ACTIVE
    assert cmd(line_001, state, "CONVEYOR_001", "STOP").accepted is True


# ------------------------------------------------------------------- 故障

def test_fault_injection_is_device_scoped_and_stops_the_line(line_001, state):
    outcome = cmd(line_001, state, "MOTOR_001", "INJECT_FAULT")
    assert outcome.accepted is True
    assert state.device_faults == {"MOTOR_001"}
    assert state.running is False


def test_fault_alias_is_supported(line_001, state):
    assert cmd(line_001, state, "MOTOR_001", "FAULT").accepted is True
    assert state.device_faults == {"MOTOR_001"}


def test_repeated_fault_injection_is_a_noop(line_001, state):
    cmd(line_001, state, "MOTOR_001", "INJECT_FAULT")
    outcome = cmd(line_001, state, "MOTOR_001", "INJECT_FAULT")
    assert (outcome.accepted, outcome.code) == (True, CODE_NOOP)


def test_fault_injection_on_a_safety_device_is_rejected(line_001, state):
    outcome = cmd(line_001, state, "LIGHT_CURTAIN_001", "INJECT_FAULT")
    assert outcome.accepted is False
    assert outcome.code == CODE_NOT_A_PROCESS_DEVICE
    assert "安全事件" in outcome.reason


def test_clear_fault_only_resets_the_addressed_device(line_001, state):
    cmd(line_001, state, "MOTOR_001", "INJECT_FAULT")
    cmd(line_001, state, "VISION_001", "INJECT_FAULT")
    outcome = cmd(line_001, state, "VISION_001", "CLEAR_FAULT")
    assert outcome.accepted is True
    assert state.device_faults == {"MOTOR_001"}
    assert state.running is False


def test_clear_fault_on_a_healthy_device_is_a_noop(line_001, state):
    outcome = cmd(line_001, state, "VISION_001", "CLEAR_FAULT")
    assert (outcome.accepted, outcome.code) == (True, CODE_NOOP)


def test_reset_clears_all_faults_regardless_of_target_device(line_001, state):
    """旧实现只有在目标是 CONVEYOR_* 时才清全部故障，现在语义与目标设备无关。"""
    cmd(line_001, state, "MOTOR_001", "INJECT_FAULT")
    cmd(line_001, state, "VISION_001", "INJECT_FAULT")
    for target in ("CONVEYOR_001", "MOTOR_001", "SAFETY_PLC_001"):
        state.device_faults = {"MOTOR_001", "VISION_001"}
        outcome = cmd(line_001, state, target, "RESET")
        assert outcome.accepted is True
        assert state.device_faults == set()
        assert "2 处" in outcome.reason


def test_reset_all_is_an_explicit_alias(line_001, state):
    cmd(line_001, state, "MOTOR_001", "INJECT_FAULT")
    assert cmd(line_001, state, "CONVEYOR_001", "RESET_ALL").accepted is True
    assert state.device_faults == set()


def test_reset_without_faults_reports_a_noop(line_001, state):
    outcome = cmd(line_001, state, "CONVEYOR_001", "RESET")
    assert (outcome.accepted, outcome.code) == (True, CODE_NOOP)


# ------------------------------------------------------------------- 模式

@pytest.mark.parametrize("command,mode", [("MODE_MANUAL", MODE_MANUAL),
                                          ("MODE_MAINTENANCE", MODE_MAINTENANCE)])
def test_mode_switch_stops_the_line_and_resets_the_manual_sequence(line_001, state, command, mode):
    state.manual_stage = 3
    outcome = cmd(line_001, state, "CONVEYOR_001", command)
    assert outcome.accepted is True
    assert state.mode == mode
    assert state.running is False
    assert state.manual_stage == 0
    assert state.manual_next_device == "FEEDER_001"


def test_switching_back_to_auto_resets_the_manual_sequence(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "MODE_MANUAL")
    state.manual_stage = 4
    outcome = cmd(line_001, state, "CONVEYOR_001", "MODE_AUTO")
    assert outcome.accepted is True
    assert state.mode == MODE_AUTO
    assert state.running is False
    assert state.manual_stage == 0
    assert state.manual_next_device == "FEEDER_001"


def test_switching_to_the_current_mode_is_a_noop(line_001, state):
    outcome = cmd(line_001, state, "CONVEYOR_001", "MODE_AUTO")
    assert (outcome.accepted, outcome.code) == (True, CODE_NOOP)


def test_mode_switch_is_blocked_during_a_safety_interlock(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "LEAKAGE")
    outcome = cmd(line_001, state, "CONVEYOR_001", "MODE_MANUAL")
    assert outcome.accepted is False
    assert outcome.code == CODE_INTERLOCK_ACTIVE
    assert state.mode == MODE_AUTO


# ------------------------------------------------------------------- 点动

def test_jog_is_rejected_in_auto_mode(line_001, state):
    outcome = cmd(line_001, state, "MOTOR_001", "JOG")
    assert outcome.accepted is False
    assert outcome.code == CODE_MODE_NOT_ALLOWED
    assert state.jog_device is None


def test_manual_jog_requires_the_expected_process_step(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "MODE_MANUAL")
    outcome = cmd(line_001, state, "MOTOR_001", "JOG")
    assert outcome.accepted is False
    assert outcome.code == CODE_MANUAL_ORDER_VIOLATION
    assert "FEEDER_001" in outcome.reason
    assert state.jog_device is None


def test_jog_is_momentary_and_expires_on_its_own(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "MODE_MANUAL")
    outcome = cmd(line_001, state, "FEEDER_001", "JOG", now=NOW, duration_ms=2000)
    assert outcome.accepted is True
    assert state.jog_device == "FEEDER_001"
    assert state.jog_until == NOW + 2.0
    assert jog_remaining_ms(state, NOW) == 2000

    assert expire_jog(state, NOW + 1.9) is None
    assert jog_remaining_ms(state, NOW + 1.9) == 100
    assert expire_jog(state, NOW + 2.0) == "FEEDER_001"
    assert state.jog_device is None
    assert jog_remaining_ms(state, NOW + 2.0) is None


def test_jog_duration_is_clamped(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "MODE_MAINTENANCE")
    cmd(line_001, state, "MOTOR_001", "JOG", now=NOW, duration_ms=1)
    assert jog_remaining_ms(state, NOW) == 200
    cmd(line_001, state, "MOTOR_001", "JOG", now=NOW, duration_ms=10_000_000)
    assert jog_remaining_ms(state, NOW) == 60000


def test_manual_mode_wraps_around_after_the_last_process_step(line_001, state):
    """死路回归测试：旧版本走完 6 道工序后 manual_next_device 变成 None，再也无法点动。"""
    cmd(line_001, state, "CONVEYOR_001", "MODE_MANUAL")
    order = line_001.process_codes
    for index, device_code in enumerate(order):
        outcome = cmd(line_001, state, device_code, "JOG", now=NOW + index)
        assert outcome.accepted is True, f"{device_code} 应当可以点动"
        expire_jog(state, NOW + index + 3.0)
    assert state.manual_cycle_count == 1
    assert state.manual_stage == 0
    assert state.manual_next_device == order[0]
    # 新一轮仍然可以继续点动
    assert cmd(line_001, state, order[0], "JOG", now=NOW + 10).accepted is True
    assert state.manual_cycle_count == 1


def test_manual_cycle_completion_is_explained_in_the_ack(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "MODE_MANUAL")
    for index, device_code in enumerate(line_001.process_codes):
        outcome = cmd(line_001, state, device_code, "JOG", now=NOW + index)
    assert "本轮全部工序已完成" in outcome.reason


def test_maintenance_mode_allows_jogging_any_healthy_device(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "MODE_MAINTENANCE")
    assert cmd(line_001, state, "PACKER_001", "JOG").accepted is True
    assert state.jog_device == "PACKER_001"


def test_jogging_a_faulted_device_is_rejected(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "MODE_MAINTENANCE")
    cmd(line_001, state, "MOTOR_001", "INJECT_FAULT")
    outcome = cmd(line_001, state, "MOTOR_001", "JOG")
    assert outcome.accepted is False
    assert outcome.code == CODE_FAULT_PRESENT


def test_jog_is_blocked_during_an_interlock(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "MODE_MANUAL")
    cmd(line_001, state, "CONVEYOR_001", "HUMAN_INTRUSION")
    outcome = cmd(line_001, state, "FEEDER_001", "JOG")
    assert outcome.accepted is False
    assert outcome.code == CODE_INTERLOCK_ACTIVE
    assert state.jog_device is None


# --------------------------------------------------------------- 安全联锁

@pytest.mark.parametrize("event", sorted(SAFETY_EVENTS))
def test_every_safety_event_stops_and_interlocks_the_line(line_001, state, event):
    outcome = cmd(line_001, state, "CONVEYOR_001", event)
    assert outcome.accepted is True
    assert state.safety_event == event
    assert state.interlock is True
    assert state.manual_reset_required is True
    assert state.alarm_horn is True
    assert state.running is False
    assert state.priority == SAFETY_EVENTS[event]["priority"]
    assert state.cause == SAFETY_EVENTS[event]["cause"]


def test_fire_cuts_mains_and_starts_fire_fighting(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "FIRE")
    assert state.main_power is False
    assert state.fire_exhaust is True
    assert state.sprinkler is True
    assert state.state_saved is False


@pytest.mark.parametrize("event,main_power", [("POWER_LOSS", False), ("VOLTAGE_SAG", True)])
def test_power_events_switch_to_ups_and_save_state(line_001, state, event, main_power):
    """市电失电会断开主电源；母线电压骤降只是供电质量下降，主电源仍在，设备进入掉电保护。"""
    cmd(line_001, state, "CONVEYOR_001", event)
    assert state.main_power is main_power
    assert state.ups_active is True
    assert state.state_saved is True
    assert state.rcd_tripped is False


def test_leakage_trips_the_rcd(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "LEAKAGE")
    assert state.rcd_tripped is True
    assert state.main_power is False


def test_repeating_the_same_safety_event_is_a_noop(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "FIRE")
    outcome = cmd(line_001, state, "CONVEYOR_001", "FIRE")
    assert (outcome.accepted, outcome.code) == (True, CODE_NOOP)


def test_safety_reset_clears_every_interlock_flag(line_001, state):
    cmd(line_001, state, "CONVEYOR_001", "FIRE")
    outcome = cmd(line_001, state, "CONVEYOR_001", "SAFETY_RESET")
    assert outcome.accepted is True
    assert state.safety_event is None
    assert state.interlock is False
    assert state.main_power is True
    assert state.ups_active is False
    assert state.state_saved is False
    assert state.manual_reset_required is False
    assert state.rcd_tripped is False
    assert state.alarm_horn is False
    assert state.fire_exhaust is False
    assert state.sprinkler is False
    assert state.priority == "P4"
    assert state.running is False
    assert cmd(line_001, state, "CONVEYOR_001", "START").accepted is True


def test_safety_reset_without_an_active_event_is_rejected(line_001, state):
    outcome = cmd(line_001, state, "CONVEYOR_001", "SAFETY_RESET")
    assert outcome.accepted is False
    assert outcome.code == CODE_NO_SAFETY_EVENT


def test_safety_reset_does_not_clear_device_faults(line_001, state):
    cmd(line_001, state, "MOTOR_001", "INJECT_FAULT")
    cmd(line_001, state, "CONVEYOR_001", "FOREIGN_OBJECT")
    cmd(line_001, state, "CONVEYOR_001", "SAFETY_RESET")
    assert state.device_faults == {"MOTOR_001"}
    assert cmd(line_001, state, "CONVEYOR_001", "START").code == CODE_FAULT_PRESENT


# ------------------------------------------------------------- 电机过热演示

def test_overheat_and_cool_down_toggle_the_thermal_demo(line_001, state):
    outcome = cmd(line_001, state, "MOTOR_001", "OVERHEAT", now=NOW)
    assert outcome.accepted is True
    assert state.overheat_active is True
    assert state.overheat_started_at == NOW

    cooling = cmd(line_001, state, "MOTOR_001", "COOL_DOWN", now=NOW + 5)
    assert cooling.accepted is True
    assert state.overheat_active is False
    assert state.overheat_started_at is None


def test_cool_down_without_overheat_is_a_noop(line_001, state):
    outcome = cmd(line_001, state, "MOTOR_001", "COOL_DOWN")
    assert (outcome.accepted, outcome.code) == (True, CODE_NOOP)


# ------------------------------------------------------------- 回执与健壮性

def test_last_command_is_recorded_for_accepted_and_rejected_commands(line_001, state):
    cmd(line_001, state, "MOTOR_001", "JOG", now=NOW)
    assert state.last_command == "JOG"
    assert state.last_command_accepted is False
    assert state.last_command_reason
    assert state.last_command_at == NOW

    cmd(line_001, state, "CONVEYOR_001", "STOP", now=NOW + 1)
    assert state.last_command_accepted is True
    assert state.last_command_at == NOW + 1


def test_command_is_case_insensitive_and_trimmed(line_001, state):
    assert cmd(line_001, state, "CONVEYOR_001", "  stop ").accepted is True
    assert state.running is False


def test_unknown_device_is_rejected(line_001, state):
    outcome = cmd(line_001, state, "MOTOR_002", "STOP")
    assert outcome.accepted is False
    assert outcome.code == CODE_UNKNOWN_DEVICE
    assert "LINE_001" in outcome.reason


def test_unknown_command_is_rejected_with_a_reason(line_001, state):
    outcome = cmd(line_001, state, "CONVEYOR_001", "SELF_DESTRUCT")
    assert outcome.accepted is False
    assert outcome.code == CODE_UNKNOWN_COMMAND
    assert "SELF_DESTRUCT" in outcome.reason


@pytest.mark.parametrize("command", [None, "", "   ", 123, ["STOP"], {"command": "STOP"}])
def test_malformed_commands_never_raise(line_001, state, command):
    """旧版本里 {"command": 123} 会抛 AttributeError 打断 MQTT 回调，这里必须只回执不抛错。"""
    outcome = cmd(line_001, state, "CONVEYOR_001", command)
    assert outcome.accepted is False
    assert outcome.code == CODE_UNKNOWN_COMMAND


def test_unknown_line_is_reported_by_the_router_lookup(catalog, make_states):
    """产线不存在时由 main.process_command 兜底回执，状态机本身只接受已知产线。"""
    states = make_states()
    assert catalog.line_or_none("LINE_999") is None
    assert states["LINE_001"].mode == MODE_AUTO


def test_every_rejection_explains_itself(line_001, state):
    probes = [
        ("CONVEYOR_001", "START"), ("CONVEYOR_001", "JOG"), ("MOTOR_002", "STOP"),
        ("CONVEYOR_001", "SAFETY_RESET"), ("LIGHT_CURTAIN_001", "INJECT_FAULT"),
        ("CONVEYOR_001", "NOPE"),
    ]
    cmd(line_001, state, "CONVEYOR_001", "MODE_MANUAL")
    cmd(line_001, state, "CONVEYOR_001", "FIRE")
    for device_code, command in probes:
        outcome = cmd(line_001, state, device_code, command)
        assert outcome.reason.strip(), f"{command} 缺少拒绝原因"
