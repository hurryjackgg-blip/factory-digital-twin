"""链路冒烟检查：把验收清单变成可重复执行的脚本。

需要 MQTT 代理已经在运行（``docker compose up -d mosquitto``），并且设备模拟器已启动。
它不依赖后端和数据库；加上 ``--api`` 时会额外校验后端告警接口。

用法：

    python tools/smoke_test.py
    python tools/smoke_test.py --line LINE_001 --api http://localhost:8080
    python tools/smoke_test.py --token <登录接口返回的 accessToken>

退出码 0 表示全部通过，否则为失败项数量。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request

import paho.mqtt.client as mqtt

CHECK_TIMEOUT = 12.0


class Probe:
    def __init__(self, host: str, port: int, line_code: str, token: str | None = None) -> None:
        self.host = host
        self.port = port
        self.line = line_code
        self.token = token
        self.suffix = line_code[-3:]
        self.telemetry: dict[str, dict] = {}
        self.acks: list[dict] = []
        self.failures: list[str] = []
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"smoke-test-{int(time.time())}")

    # ------------------------------------------------------------------ 基础设施

    def code(self, device_type: str) -> str:
        return f"{device_type}_{self.suffix}"

    def start(self) -> None:
        self.client.on_message = self._on_message
        self.client.connect(self.host, self.port, 60)
        self.client.subscribe([("factory/+/+/telemetry", 0), ("factory/+/+/command-ack", 1)])
        self.client.loop_start()

    def stop(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()

    def _on_message(self, _client, _userdata, message) -> None:
        try:
            payload = json.loads(message.payload.decode("utf-8"))
        except ValueError:
            return
        if message.topic.endswith("/command-ack"):
            self.acks.append(payload)
        else:
            self.telemetry[payload.get("deviceCode", "")] = payload

    def command(self, device_type: str, command: str, **extra) -> None:
        body = json.dumps({"command": command, **extra})
        self.client.publish(f"factory/{self.line}/{self.code(device_type)}/command", body, qos=1)

    def last_ack(self) -> dict | None:
        return self.acks[-1] if self.acks else None

    # ------------------------------------------------------------------ 断言辅助

    def wait(self, description: str, predicate, timeout: float = CHECK_TIMEOUT) -> bool:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if predicate():
                print(f"  [OK]   {description}")
                return True
            time.sleep(0.1)
        print(f"  [FAIL] {description}（等待 {timeout}s 未满足）")
        self.failures.append(description)
        return False

    def expect_telemetry(self, device_type: str, description: str, predicate) -> bool:
        code = self.code(device_type)
        return self.wait(description, lambda: code in self.telemetry and predicate(self.telemetry[code]))

    def expect_ack(self, expected_command: str, accepted: bool, description: str) -> bool:
        state: dict = {"seen": None}

        def matched() -> bool:
            for ack in reversed(self.acks):
                if ack.get("command", "").upper() == expected_command.upper():
                    state["seen"] = ack
                    return ack.get("accepted") is accepted
            return False

        if self.wait(description, matched):
            return True
        print(f"         最近回执：{json.dumps(state['seen'], ensure_ascii=False) if state['seen'] else '无'}")
        return False

    def metric(self, device_type: str, key: str):
        payload = self.telemetry.get(self.code(device_type), {})
        return (payload.get("metrics") or {}).get(key)

    def status(self, device_type: str):
        return self.telemetry.get(self.code(device_type), {}).get("status")


def api_alarms(base_url: str, token: str | None) -> list[dict]:
    request = urllib.request.Request(f"{base_url.rstrip('/')}/api/alarms?status=OPEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


def run_checks(probe: Probe, api: str | None) -> int:
    print("== 1. 遥测链路 ==")
    probe.wait("收到工序设备遥测", lambda: len(probe.telemetry) >= 16)
    probe.expect_telemetry("CONVEYOR", "主输送机初始为运行中", lambda item: item["status"] == "RUNNING")
    probe.expect_telemetry("MOTOR", "驱动电机上报温度", lambda item: "temperature" in item["metrics"])
    probe.expect_telemetry("SAFETY_PLC", "安全 PLC 上报运行模式",
                           lambda item: item["metrics"].get("mode") in ("AUTO", "MANUAL", "MAINTENANCE"))

    print("== 2. 启动/停止闭环 ==")
    probe.command("CONVEYOR", "STOP")
    probe.expect_ack("STOP", True, "STOP 回执为已接受")
    probe.expect_telemetry("CONVEYOR", "停止后输送速度为 0", lambda item: item["metrics"]["speed"] == 0)
    probe.expect_telemetry("CONVEYOR", "停止后状态为已停止", lambda item: item["status"] == "STOPPED")
    probe.command("CONVEYOR", "START")
    probe.expect_ack("START", True, "START 回执为已接受")
    probe.expect_telemetry("CONVEYOR", "启动后恢复运行", lambda item: item["status"] == "RUNNING")

    print("== 3. 故障注入与复位 ==")
    probe.command("MOTOR", "INJECT_FAULT")
    probe.expect_ack("INJECT_FAULT", True, "故障注入回执为已接受")
    probe.expect_telemetry("MOTOR", "电机状态为 FAULT", lambda item: item["status"] == "FAULT")
    probe.expect_telemetry("CONVEYOR", "故障时整线停止", lambda item: item["status"] == "STOPPED")
    probe.command("CONVEYOR", "RESET")
    probe.expect_ack("RESET", True, "整线复位回执为已接受")
    probe.expect_telemetry("MOTOR", "复位后电机不再是 FAULT", lambda item: item["status"] != "FAULT")
    probe.command("CONVEYOR", "START")
    probe.expect_ack("START", True, "复位后可重新启动")

    print("== 4. 手动模式顺序放行 ==")
    probe.command("CONVEYOR", "MODE_MANUAL")
    probe.expect_ack("MODE_MANUAL", True, "切换到手动模式")
    probe.command("MOTOR", "JOG")
    probe.expect_ack("JOG", False, "跳过前置工序的点动被拒绝")
    probe.wait("拒绝原因指向首道工序", lambda: "FEEDER" in str((probe.last_ack() or {}).get("reason", "")))
    probe.command("FEEDER", "JOG", durationMs=1000)
    probe.expect_ack("JOG", True, "按顺序点动首道工序被接受")
    probe.expect_telemetry("FEEDER", "手动模式点动后 FEEDER 运行", lambda item: item["status"] == "RUNNING")
    probe.wait("点动自动结束（瞬时动作）",
               lambda: probe.status("FEEDER") == "STOPPED" and "jogRemainingMs" not in probe.telemetry.get(
                   probe.code("FEEDER"), {}).get("metrics", {}), timeout=8.0)
    probe.command("CONVEYOR", "MODE_AUTO")
    probe.expect_ack("MODE_AUTO", True, "切回自动模式")

    print("== 5. 电机过热告警链路 ==")
    probe.command("MOTOR", "OVERHEAT")
    probe.expect_ack("OVERHEAT", True, "模拟过热回执为已接受")
    probe.wait("电机温度跨过 75 ℃ 告警阈值",
               lambda: (probe.metric("MOTOR", "temperature") or 0) >= 75, timeout=15.0)
    probe.wait("遥测标记 overheatActive", lambda: probe.metric("MOTOR", "overheatActive") is True)
    probe.command("MOTOR", "COOL_DOWN")
    probe.expect_ack("COOL_DOWN", True, "降温回执为已接受")
    probe.wait("温度回落到阈值以下", lambda: (probe.metric("MOTOR", "temperature") or 99) < 75, timeout=10.0)

    print("== 6. 安全联锁闭环 ==")
    probe.command("CONVEYOR", "FIRE")
    probe.expect_ack("FIRE", True, "火灾联锁回执为已接受")
    probe.expect_telemetry("SAFETY_PLC", "安全 PLC 进入联锁",
                           lambda item: item["status"] == "INTERLOCK" and item["metrics"]["safetyEvent"] == "FIRE")
    probe.expect_telemetry("SMOKE", "烟感进入报警", lambda item: item["status"] == "ALARM")
    probe.expect_telemetry("CONVEYOR", "联锁期间工序设备状态为 INTERLOCK",
                           lambda item: item["status"] == "INTERLOCK")
    probe.command("CONVEYOR", "START")
    probe.expect_ack("START", False, "联锁未复位时禁止启动")
    probe.command("CONVEYOR", "SAFETY_RESET")
    probe.expect_ack("SAFETY_RESET", True, "人工复位被接受")
    probe.expect_telemetry("SAFETY_PLC", "复位后安全事件回到 NONE",
                           lambda item: item["metrics"]["safetyEvent"] == "NONE")
    probe.command("CONVEYOR", "START")
    probe.expect_ack("START", True, "复位后可重新启动")

    print("== 7. 指令健壮性 ==")
    probe.command("CONVEYOR", "NOT_A_REAL_COMMAND")
    probe.expect_ack("NOT_A_REAL_COMMAND", False, "未知指令被拒绝且带原因")
    probe.command("MOTOR_999", "STOP")
    probe.wait("未知设备编号被拒绝", lambda: (probe.last_ack() or {}).get("accepted") is False)

    print("== 8. 后端告警接口 ==")
    if not api:
        print("  [SKIP] 未提供 --api，跳过告警接口校验")
    else:
        try:
            alarms = api_alarms(api, probe.token)
            titles = {item.get("title") for item in alarms}
            probe.wait(f"后端存在高温/火灾告警（当前 OPEN：{len(alarms)} 条）",
                       lambda: bool({"电机温度过高", "火灾联锁启动"} & titles), timeout=15.0)
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            print(f"  [FAIL] 无法访问后端告警接口：{error}")
            probe.failures.append("后端告警接口不可用")

    return len(probe.failures)


def main() -> int:
    parser = argparse.ArgumentParser(description="设备模拟器链路冒烟检查")
    parser.add_argument("--host", default="localhost", help="MQTT 代理地址")
    parser.add_argument("--port", type=int, default=1883, help="MQTT 代理端口")
    parser.add_argument("--line", default="LINE_001", help="被测产线编号")
    parser.add_argument("--api", default=None, help="后端地址，例如 http://localhost:8080")
    parser.add_argument("--token", default=None, help="可选：登录接口返回的 accessToken")
    args = parser.parse_args()

    probe = Probe(args.host, args.port, args.line, args.token)
    try:
        probe.start()
    except OSError as error:
        print(f"无法连接 MQTT {args.host}:{args.port}：{error}")
        return 1
    try:
        failures = run_checks(probe, args.api)
    finally:
        probe.stop()

    print()
    if failures:
        print(f"冒烟检查失败：{failures} 项未通过")
        return failures
    print("冒烟检查全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
