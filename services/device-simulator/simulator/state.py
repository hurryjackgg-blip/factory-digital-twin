"""产线状态机。

设计要点：**所有时间都由调用方显式传入**（``now`` / ``elapsed``），函数本身不读
系统时钟，因此手动顺序放行、点动超时、联锁复位这些行为都能被单元测试直接驱动。

指令分三类：

- 整线指令：``START`` / ``STOP`` / ``RESET`` / ``RESET_ALL`` / ``MODE_*``
- 单机指令：``INJECT_FAULT``（``FAULT`` 同义）/ ``CLEAR_FAULT`` / ``JOG`` / ``OVERHEAT`` / ``COOL_DOWN``
- 安全指令：``FOREIGN_OBJECT`` / ``HUMAN_INTRUSION`` / ``FIRE`` / ``POWER_LOSS`` / ``VOLTAGE_SAG`` / ``LEAKAGE`` / ``SAFETY_RESET``

每条指令都会返回 :class:`CommandOutcome`，由 ``main`` 转成 ``command-ack`` 回执。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .catalog import LineSpec
from .metrics import motion_factor

MODE_AUTO = "AUTO"
MODE_MANUAL = "MANUAL"
MODE_MAINTENANCE = "MAINTENANCE"
MODES = (MODE_AUTO, MODE_MANUAL, MODE_MAINTENANCE)
MODE_LABELS = {MODE_AUTO: "自动模式", MODE_MANUAL: "手动模式", MODE_MAINTENANCE: "检修模式"}

STATUS_RUNNING = "RUNNING"
STATUS_STOPPED = "STOPPED"
STATUS_FAULT = "FAULT"
STATUS_INTERLOCK = "INTERLOCK"
STATUS_ALARM = "ALARM"

SAFETY_EVENTS: dict[str, dict[str, str]] = {
    "FOREIGN_OBJECT": {"priority": "P2", "cause": "检测到工件掉落/塑料碎屑，存在卡料堵转风险"},
    "HUMAN_INTRUSION": {"priority": "P1", "cause": "安全光栅被遮挡，疑似人员进入危险区"},
    "FIRE": {"priority": "P1", "cause": "烟雾、温度或可燃气体达到火灾联锁阈值"},
    "POWER_LOSS": {"priority": "P2", "cause": "市电失电，控制电源已切换 UPS"},
    "VOLTAGE_SAG": {"priority": "P2", "cause": "母线电压骤降，设备进入掉电保护"},
    "LEAKAGE": {"priority": "P1", "cause": "检测到设备外壳漏电或接地故障"},
}

POWER_LOSS_EVENTS = ("POWER_LOSS", "VOLTAGE_SAG")
MAINS_CUT_EVENTS = ("FIRE", "POWER_LOSS", "LEAKAGE")

COMMAND_START = "START"
COMMAND_STOP = "STOP"
COMMAND_RESET = "RESET"
COMMAND_RESET_ALL = "RESET_ALL"
COMMAND_INJECT_FAULT = "INJECT_FAULT"
COMMAND_FAULT = "FAULT"
COMMAND_CLEAR_FAULT = "CLEAR_FAULT"
COMMAND_JOG = "JOG"
COMMAND_SAFETY_RESET = "SAFETY_RESET"
COMMAND_OVERHEAT = "OVERHEAT"
COMMAND_COOL_DOWN = "COOL_DOWN"

CODE_ACCEPTED = "ACCEPTED"
CODE_NOOP = "NOOP"
CODE_UNKNOWN_COMMAND = "UNKNOWN_COMMAND"
CODE_UNKNOWN_DEVICE = "UNKNOWN_DEVICE"
CODE_NOT_A_PROCESS_DEVICE = "NOT_A_PROCESS_DEVICE"
CODE_MODE_NOT_ALLOWED = "MODE_NOT_ALLOWED"
CODE_INTERLOCK_ACTIVE = "INTERLOCK_ACTIVE"
CODE_FAULT_PRESENT = "FAULT_PRESENT"
CODE_RESET_REQUIRED = "RESET_REQUIRED"
CODE_MANUAL_ORDER_VIOLATION = "MANUAL_ORDER_VIOLATION"
CODE_NO_SAFETY_EVENT = "NO_SAFETY_EVENT"

MIN_JOG_MS = 200
MAX_JOG_MS = 60000


@dataclass(frozen=True)
class CommandOutcome:
    accepted: bool
    code: str
    reason: str


def _accepted(code: str, reason: str) -> CommandOutcome:
    return CommandOutcome(True, code, reason)


def _rejected(code: str, reason: str) -> CommandOutcome:
    return CommandOutcome(False, code, reason)


@dataclass
class LineState:
    """一条产线的全部运行状态。"""

    line_code: str
    mode: str = MODE_AUTO
    running: bool = True
    device_faults: set[str] = field(default_factory=set)
    jog_device: str | None = None
    jog_until: float | None = None
    jog_duration_ms: int = 3000
    manual_stage: int = 0
    manual_cycle_count: int = 0
    product_count: float = 0.0
    run_seconds: float = 0.0
    run_clock_at: float | None = None
    overheat_active: bool = False
    overheat_started_at: float | None = None
    safety_event: str | None = None
    priority: str = "P4"
    interlock: bool = False
    main_power: bool = True
    ups_active: bool = False
    state_saved: bool = False
    manual_reset_required: bool = False
    rcd_tripped: bool = False
    alarm_horn: bool = False
    fire_exhaust: bool = False
    sprinkler: bool = False
    cause: str = "安全系统正常"
    manual_next_device: str | None = None
    last_command: str | None = None
    last_command_accepted: bool = True
    last_command_reason: str = ""
    last_command_at: float | None = None


def new_line_state(line: LineSpec, *, index: int, running: bool = True,
                   jog_duration_ms: int = 3000) -> LineState:
    """初始状态：AUTO 模式运行中，累计产量按产线序号错开，避免多条线数据完全一样。"""
    state = LineState(line_code=line.code, running=running, jog_duration_ms=jog_duration_ms,
                      product_count=float(index * 180))
    state.manual_next_device = line.devices[0].code if line.devices else None
    return state


def mode_label(mode: str) -> str:
    return MODE_LABELS.get(mode, mode)


def is_auto_running(state: LineState) -> bool:
    """自动联动是否正在出料：自动模式 + 已启动 + 无故障 + 无联锁 + 主电源正常。"""
    return (state.mode == MODE_AUTO and state.running and not state.device_faults
            and not state.interlock and state.main_power)


def update_run_clock(state: LineState, now: float, initial_dt: float = 0.0) -> None:
    previous = state.run_clock_at
    if is_auto_running(state):
        state.run_seconds += max(0.0, initial_dt if previous is None else now - previous)
    state.run_clock_at = now


def expire_jog(state: LineState, now: float) -> str | None:
    """点动到时就自动结束，返回刚刚结束点动的设备编号。"""
    if state.jog_device is None:
        return None
    if state.jog_until is not None and now >= state.jog_until:
        finished = state.jog_device
        state.jog_device = None
        state.jog_until = None
        return finished
    return None


def jog_remaining_ms(state: LineState, now: float) -> int | None:
    if state.jog_device is None or state.jog_until is None:
        return None
    return max(0, int(round((state.jog_until - now) * 1000)))


def device_status(state: LineState, code: str, *, running: bool, interlocked: bool) -> str:
    """单台工序设备的对外状态。故障优先，其次联锁。"""
    if code in state.device_faults:
        return STATUS_FAULT
    if interlocked:
        return STATUS_INTERLOCK
    return STATUS_RUNNING if running else STATUS_STOPPED


def safety_device_status(device_type: str, *, affected_types: set[str], interlock: bool) -> str:
    if device_type == "SAFETY_PLC" and interlock:
        return STATUS_INTERLOCK
    if device_type in affected_types:
        return STATUS_ALARM
    return STATUS_RUNNING


def reset_all_faults(state: LineState) -> int:
    cleared = len(state.device_faults)
    state.device_faults.clear()
    state.jog_device = None
    state.jog_until = None
    return cleared


def _is_known_device(line: LineSpec, code: str) -> bool:
    return code in line.process_codes or code in line.safety_codes


def _apply_safety_event(state: LineState, event: str) -> CommandOutcome:
    config = SAFETY_EVENTS[event]
    if state.safety_event == event:
        return _accepted(CODE_NOOP, f"{event} 已经处于激活状态")
    state.running = False
    state.safety_event = event
    state.priority = config["priority"]
    state.interlock = True
    state.manual_reset_required = True
    state.alarm_horn = True
    state.state_saved = event in POWER_LOSS_EVENTS
    state.ups_active = event in POWER_LOSS_EVENTS
    state.main_power = event not in MAINS_CUT_EVENTS
    state.rcd_tripped = event == "LEAKAGE"
    state.fire_exhaust = event == "FIRE"
    state.sprinkler = event == "FIRE"
    state.cause = config["cause"]
    state.jog_device = None
    state.jog_until = None
    return _accepted(CODE_ACCEPTED, f"已触发{event}（{config['priority']}），整线停机并联锁，需人工复位")


def _apply_mode(state: LineState, line: LineSpec, mode: str) -> CommandOutcome:
    if state.mode == mode:
        return _accepted(CODE_NOOP, f"当前已经是{mode_label(mode)}")
    state.mode = mode
    state.running = False
    state.jog_device = None
    state.jog_until = None
    state.manual_stage = 0
    state.manual_cycle_count = 0
    state.manual_next_device = line.devices[0].code if line.devices else None
    return _accepted(CODE_ACCEPTED, f"已切换到{mode_label(mode)}，产线保持停止，等待人工启动或点动")


def _apply_jog(state: LineState, line: LineSpec, device_code: str, *, now: float,
               duration_ms: int | None) -> CommandOutcome:
    requested = state.jog_duration_ms if duration_ms is None else int(duration_ms)
    duration = min(max(requested, MIN_JOG_MS), MAX_JOG_MS)
    if state.mode == MODE_MANUAL:
        index = line.process_index(device_code)
        if index != state.manual_stage:
            expected = line.devices[state.manual_stage].code if state.manual_stage < len(line.devices) else line.devices[0].code
            return _rejected(CODE_MANUAL_ORDER_VIOLATION,
                             f"手动模式必须按工艺顺序逐段点动，当前允许 {expected}")
        next_index = (index + 1) % len(line.devices)
        completed_round = next_index == 0
        if completed_round:
            state.manual_cycle_count += 1
        state.manual_stage = next_index
        state.manual_next_device = line.devices[next_index].code
        suffix = "；本轮全部工序已完成，已回到首道工序" if completed_round else ""
    else:
        suffix = ""
    state.jog_device = device_code
    state.jog_until = now + duration / 1000
    limit = int(motion_factor(state.mode) * 100)
    return _accepted(CODE_ACCEPTED, f"{device_code} 进入 {duration} ms 限速点动（{limit}% 速度）{suffix}")


def apply_command(line: LineSpec, state: LineState, device_code: str, command: str, *,
                  now: float, duration_ms: int | None = None) -> CommandOutcome:
    """执行一条指令并更新状态，返回可回执的执行结果。"""
    update_run_clock(state, now)
    normalized = "" if command is None else str(command).strip().upper()
    device_code = "" if device_code is None else str(device_code)
    outcome = _dispatch(line, state, device_code, normalized, now=now, duration_ms=duration_ms)
    state.last_command = normalized or "UNKNOWN"
    state.last_command_accepted = outcome.accepted
    state.last_command_reason = outcome.reason
    state.last_command_at = now
    return outcome


def _dispatch(line: LineSpec, state: LineState, device_code: str, command: str, *,
              now: float, duration_ms: int | None) -> CommandOutcome:
    if not command:
        return _rejected(CODE_UNKNOWN_COMMAND, "指令为空")
    if not _is_known_device(line, device_code):
        return _rejected(CODE_UNKNOWN_DEVICE, f"{device_code} 不属于 {line.code}")

    device = line.device(device_code)

    if command == COMMAND_START:
        if state.interlock or state.safety_event:
            return _rejected(CODE_INTERLOCK_ACTIVE, "安全联锁未复位，请先执行人工复位")
        if state.manual_reset_required:
            return _rejected(CODE_RESET_REQUIRED, "需要先完成人工复位")
        if state.device_faults:
            faults = "、".join(sorted(state.device_faults))
            return _rejected(CODE_FAULT_PRESENT, f"存在未复位故障：{faults}")
        if state.mode != MODE_AUTO:
            return _rejected(CODE_MODE_NOT_ALLOWED, f"当前为{mode_label(state.mode)}，整线启动仅允许在自动模式")
        state.running = True
        state.jog_device = None
        state.jog_until = None
        return _accepted(CODE_ACCEPTED, "自动模式启动指令已执行，各工序按节拍联动")

    if command == COMMAND_STOP:
        state.running = False
        state.jog_device = None
        state.jog_until = None
        return _accepted(CODE_ACCEPTED, "整线停止指令已执行，设备保持停止等待启动或点动")

    if command in (COMMAND_INJECT_FAULT, COMMAND_FAULT):
        if device is None:
            return _rejected(CODE_NOT_A_PROCESS_DEVICE, "安全设备不支持单机故障注入，请使用对应的安全事件指令")
        if device.code in state.device_faults:
            return _accepted(CODE_NOOP, f"{device.code} 已处于故障状态")
        state.device_faults.add(device.code)
        state.running = False
        state.jog_device = None
        state.jog_until = None
        return _accepted(CODE_ACCEPTED, f"已注入 {device.code} 单机故障，整线停机并生成告警")

    if command in (COMMAND_RESET, COMMAND_RESET_ALL):
        cleared = reset_all_faults(state)
        state.running = False
        if cleared == 0:
            return _accepted(CODE_NOOP, "当前没有需要复位的设备故障")
        return _accepted(CODE_ACCEPTED, f"已清除 {cleared} 处设备故障，产线保持停止，请确认后重新启动")

    if command == COMMAND_CLEAR_FAULT:
        if device is None:
            return _rejected(CODE_NOT_A_PROCESS_DEVICE, "安全设备不支持单机复位")
        if device.code not in state.device_faults:
            return _accepted(CODE_NOOP, f"{device.code} 当前没有故障")
        state.device_faults.discard(device.code)
        state.running = False
        state.jog_device = None
        state.jog_until = None
        return _accepted(CODE_ACCEPTED, f"{device.code} 故障已复位，产线保持停止")

    if command in SAFETY_EVENTS:
        return _apply_safety_event(state, command)

    if command == COMMAND_SAFETY_RESET:
        if not state.safety_event and not state.interlock:
            return _rejected(CODE_NO_SAFETY_EVENT, "当前没有需要人工复位的安全联锁")
        state.running = False
        state.jog_device = None
        state.jog_until = None
        state.safety_event = None
        state.priority = "P4"
        state.interlock = False
        state.main_power = True
        state.ups_active = False
        state.state_saved = False
        state.manual_reset_required = False
        state.rcd_tripped = False
        state.alarm_horn = False
        state.fire_exhaust = False
        state.sprinkler = False
        state.cause = "已人工复位，等待启动"
        return _accepted(CODE_ACCEPTED, "安全联锁已复位，等待人工启动")

    if command in ("MODE_AUTO", "MODE_MANUAL", "MODE_MAINTENANCE"):
        if state.interlock:
            return _rejected(CODE_INTERLOCK_ACTIVE, "安全联锁动作中，禁止切换运行模式，请先人工复位")
        return _apply_mode(state, line, command.removeprefix("MODE_"))

    if command == COMMAND_JOG:
        if state.interlock:
            return _rejected(CODE_INTERLOCK_ACTIVE, "安全联锁动作中，禁止点动")
        if state.mode not in (MODE_MANUAL, MODE_MAINTENANCE):
            return _rejected(CODE_MODE_NOT_ALLOWED, "点动仅在手动模式或检修模式下可用")
        if device is None:
            return _rejected(CODE_NOT_A_PROCESS_DEVICE, "安全设备不支持点动")
        if device.code in state.device_faults:
            return _rejected(CODE_FAULT_PRESENT, f"{device.code} 处于故障状态，请先复位")
        return _apply_jog(state, line, device.code, now=now, duration_ms=duration_ms)

    if command == COMMAND_OVERHEAT:
        state.overheat_active = True
        state.overheat_started_at = now
        return _accepted(CODE_ACCEPTED, "已注入电机过热，温度将持续爬升至高温告警阈值以上")

    if command == COMMAND_COOL_DOWN:
        was_active = state.overheat_active
        state.overheat_active = False
        state.overheat_started_at = None
        return _accepted(CODE_ACCEPTED if was_active else CODE_NOOP,
                         "电机过热已解除，温度回落至正常区间" if was_active else "当前没有激活的电机过热")

    return _rejected(CODE_UNKNOWN_COMMAND, f"不支持的命令 {command}")
