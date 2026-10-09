import json
import math
import os
import random
import time

import paho.mqtt.client as mqtt
from .payload import telemetry

BROKER = os.getenv("MQTT_BROKER_HOST", "localhost")
PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))

LINE_CONFIGS = {
    "LINE_001": {
        "name": "智能装配一线", "rate": 0.72,
        "devices": [("FEEDER", "自动上料机"), ("CONVEYOR", "主输送机"), ("MOTOR", "驱动电机"),
                    ("VISION", "视觉检测机"), ("ROBOT", "六轴装配机器人"), ("PACKER", "自动封装机")],
    },
    "LINE_002": {
        "name": "分拣包装二线", "rate": 0.58,
        "devices": [("FEEDER", "自动上料机"), ("CONVEYOR", "主输送机"), ("MOTOR", "驱动电机"),
                    ("WEIGH", "动态称重机"), ("SORTER", "伺服分拣机"), ("PACKER", "自动封装机")],
    },
    "LINE_003": {
        "name": "柔性制造三线", "rate": 0.43,
        "devices": [("FEEDER", "振动上料机"), ("CONVEYOR", "柔性输送机"), ("MOTOR", "伺服驱动电机"),
                    ("VISION", "三维视觉检测机"), ("ROBOT", "柔性装配机器人"), ("PALLETIZER", "码垛工作站")],
    },
}

SAFETY_DEVICES = [
    ("PHOTOELECTRIC", "异物光电传感器"), ("PRESSURE", "皮带压力传感器"),
    ("METAL_DETECTOR", "金属探测器"), ("LIGHT_CURTAIN", "安全光栅"),
    ("SMOKE", "烟雾探测器"), ("HEAT", "消防温感探测器"),
    ("GAS", "可燃气体探测器"), ("POWER_MONITOR", "供电质量监测器"),
    ("LEAKAGE", "漏电保护器"), ("SAFETY_PLC", "安全联锁控制器"),
]

EVENT_CONFIG = {
    "FOREIGN_OBJECT": {"priority": "P2", "cause": "检测到工件掉落/塑料碎屑，存在卡料堵转风险"},
    "HUMAN_INTRUSION": {"priority": "P1", "cause": "安全光栅被遮挡，疑似人员进入危险区"},
    "FIRE": {"priority": "P1", "cause": "烟雾、温度或可燃气体达到火灾联锁阈值"},
    "POWER_LOSS": {"priority": "P2", "cause": "市电失电，控制电源已切换 UPS"},
    "VOLTAGE_SAG": {"priority": "P2", "cause": "母线电压骤降，设备进入掉电保护"},
    "LEAKAGE": {"priority": "P1", "cause": "检测到设备外壳漏电或接地故障"},
}

SAFETY_EVENT_DEVICES = {
    "FOREIGN_OBJECT": {"PHOTOELECTRIC", "PRESSURE", "METAL_DETECTOR"},
    "HUMAN_INTRUSION": {"LIGHT_CURTAIN"},
    "FIRE": {"SMOKE", "HEAT", "GAS"},
    "POWER_LOSS": {"POWER_MONITOR"},
    "VOLTAGE_SAG": {"POWER_MONITOR"},
    "LEAKAGE": {"LEAKAGE"},
}


def device_code(device_type: str, line_code: str) -> str:
    return f"{device_type}_{line_code[-3:]}"


def process_index(line_code: str, target_device: str) -> int:
    for index, (device_type, _name) in enumerate(LINE_CONFIGS[line_code]["devices"]):
        if device_code(device_type, line_code) == target_device:
            return index
    return -1


def metrics_for(device_type: str, running: bool, elapsed: float, temperature: float,
                product_count: int, line_index: int) -> dict:
    phase = elapsed / (7 + line_index)
    if device_type == "CONVEYOR":
        return {"speed": round(1.55 + line_index * .12 + .12 * math.sin(phase), 3) if running else 0,
                "productCount": product_count, "cycleTime": round(4.8 - line_index * .35, 2)}
    if device_type == "MOTOR":
        return {"temperature": round(temperature, 2),
                "current": round(5.4 + line_index * .45 + random.uniform(-.25, .25), 2) if running else 0,
                "speed": round(1420 + line_index * 55 + random.uniform(-12, 12), 1) if running else 0,
                "power": round(3.6 + line_index * .4, 2) if running else 0}
    if device_type == "FEEDER":
        return {"speed": round(28 + line_index * 3 + random.uniform(-1, 1), 1) if running else 0,
                "detected": running}
    if device_type == "VISION":
        return {"passRate": round(99.35 - line_index * .18 + random.uniform(-.08, .08), 2),
                "detected": running and int(elapsed) % 3 != 0}
    if device_type == "ROBOT":
        return {"cycleTime": round(3.8 + line_index * .25 + random.uniform(-.08, .08), 2),
                "pressure": round(.58 + random.uniform(-.02, .02), 2)}
    if device_type == "WEIGH":
        return {"weight": round(2.45 + random.uniform(-.04, .04), 3), "passRate": 99.1}
    if device_type == "SORTER":
        return {"cycleTime": round(2.8 + random.uniform(-.06, .06), 2), "pressure": .6}
    if device_type in ("PACKER", "PALLETIZER"):
        return {"productCount": product_count, "cycleTime": round(5.2 + line_index * .3, 2)}
    return {"detected": running}


def safety_metrics(device_type: str, state: dict, line_index: int) -> dict:
    event = state["safety_event"]
    if device_type == "PHOTOELECTRIC":
        return {"blocked": event == "FOREIGN_OBJECT", "responseMs": 18}
    if device_type == "PRESSURE":
        return {"load": 86.4 if event == "FOREIGN_OBJECT" else round(31 + line_index * 2.6, 1), "threshold": 70}
    if device_type == "METAL_DETECTOR":
        return {"metalDetected": event == "FOREIGN_OBJECT", "sensitivity": 92}
    if device_type == "LIGHT_CURTAIN":
        return {"blocked": event == "HUMAN_INTRUSION", "responseMs": 12, "safetyLevel": "Type 4"}
    if device_type == "SMOKE":
        return {"smoke": 82 if event == "FIRE" else 3, "threshold": 35}
    if device_type == "HEAT":
        return {"temperature": 88 if event == "FIRE" else round(29 + line_index * 1.2, 1), "threshold": 68}
    if device_type == "GAS":
        return {"lel": 38 if event == "FIRE" else 1, "threshold": 20}
    if device_type == "POWER_MONITOR":
        voltage = 0 if event == "POWER_LOSS" else (152 if event == "VOLTAGE_SAG" else 380)
        return {"voltage": voltage, "frequency": 50, "upsActive": state["ups_active"], "stateSaved": state["state_saved"]}
    if device_type == "LEAKAGE":
        return {"leakageCurrent": 46 if event == "LEAKAGE" else 2.1, "tripThreshold": 30, "rcdTripped": state["rcd_tripped"]}
    return {
        "mode": state["mode"], "safetyEvent": event or "NONE", "priority": state["priority"],
        "interlockActive": state["interlock"], "mainPower": state["main_power"],
        "upsActive": state["ups_active"], "stateSaved": state["state_saved"],
        "manualResetRequired": state["manual_reset_required"], "alarmHorn": state["alarm_horn"],
        "fireExhaust": state["fire_exhaust"], "sprinkler": state["sprinkler"],
        "speedLimit": 0.2 if state["mode"] == "MAINTENANCE" else (0.08 if state["mode"] == "MANUAL" else 1.0),
        "jogOnly": state["mode"] in ("MANUAL", "MAINTENANCE"),
        "processInterlockBypass": state["mode"] == "MAINTENANCE",
        "manualNextDevice": state["manual_next_device"] or "无",
        "processGate": "按工艺顺序放行" if state["mode"] == "MANUAL" else ("检修可选择任意单机" if state["mode"] == "MAINTENANCE" else "全线自动联动"),
        "humanProtectionBypassable": False, "cause": state["cause"],
    }


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="device-simulator")
    states = {code: {"running": True, "device_faults": set(), "jog_device": None,
                     "product_count": float(index * 180),
                     "mode": "AUTO", "manual_stage": 0, "manual_next_device": None,
                     "safety_event": None, "priority": "P4", "interlock": False,
                     "main_power": True, "ups_active": False, "state_saved": False,
                     "manual_reset_required": False, "rcd_tripped": False, "alarm_horn": False,
                     "fire_exhaust": False, "sprinkler": False, "cause": "安全系统正常"}
              for index, code in enumerate(LINE_CONFIGS)}

    def on_connect(connected_client, _userdata, _flags, reason_code, _properties):
        if reason_code == 0:
            result, _message_id = connected_client.subscribe("factory/+/+/command", qos=1)
            if result == mqtt.MQTT_ERR_SUCCESS:
                print("MQTT command subscription active: factory/+/+/command")
            else:
                print(f"MQTT command subscription failed with code {result}")
        else:
            print(f"MQTT connection failed with reason code {reason_code}")

    def on_command(_client, _userdata, message):
        try:
            parts = message.topic.split("/")
            line_code = parts[1]
            target_device = parts[2]
            command = json.loads(message.payload.decode()).get("command", "").upper()
            state = states[line_code]
            if command == "START" and state["mode"] == "AUTO" and not state["manual_reset_required"] and not state["device_faults"]:
                state.update(running=True, jog_device=None)
            elif command == "STOP": state.update(running=False, jog_device=None)
            elif command in ("FAULT", "INJECT_FAULT"):
                state["device_faults"].add(target_device)
                state.update(running=False, jog_device=None)
            elif command in ("RESET", "CLEAR_FAULT"):
                if target_device.startswith("CONVEYOR_"):
                    state["device_faults"].clear()
                else:
                    state["device_faults"].discard(target_device)
                state.update(running=False, jog_device=None)
            elif command in EVENT_CONFIG:
                config = EVENT_CONFIG[command]
                state.update(running=False, safety_event=command, priority=config["priority"],
                             interlock=True, manual_reset_required=True, alarm_horn=True,
                             state_saved=command in ("POWER_LOSS", "VOLTAGE_SAG"),
                             ups_active=command in ("POWER_LOSS", "VOLTAGE_SAG"),
                             main_power=command not in ("FIRE", "POWER_LOSS", "LEAKAGE"),
                             rcd_tripped=command == "LEAKAGE", fire_exhaust=command == "FIRE",
                             sprinkler=command == "FIRE", cause=config["cause"])
            elif command == "SAFETY_RESET":
                state.update(running=False, jog_device=None, safety_event=None, priority="P4", interlock=False,
                             main_power=True, ups_active=False, state_saved=False,
                             manual_reset_required=False, rcd_tripped=False, alarm_horn=False,
                             fire_exhaust=False, sprinkler=False, cause="已人工复位，等待启动")
            elif command in ("MODE_AUTO", "MODE_MANUAL", "MODE_MAINTENANCE"):
                state["mode"] = command.removeprefix("MODE_")
                state.update(running=False, jog_device=None, manual_stage=0,
                             manual_next_device=device_code(LINE_CONFIGS[line_code]["devices"][0][0], line_code))
            elif command == "JOG" and state["mode"] in ("MANUAL", "MAINTENANCE") and not state["interlock"]:
                if target_device not in state["device_faults"]:
                    target_index = process_index(line_code, target_device)
                    if state["mode"] == "MANUAL" and target_index != state["manual_stage"]:
                        print(f"Manual gate rejected {target_device}; expected process index {state['manual_stage']}")
                    elif target_index >= 0:
                        state.update(running=False, jog_device=target_device)
                        if state["mode"] == "MANUAL":
                            next_index = target_index + 1
                            state["manual_stage"] = next_index
                            state["manual_next_device"] = (device_code(LINE_CONFIGS[line_code]["devices"][next_index][0], line_code)
                                                             if next_index < len(LINE_CONFIGS[line_code]["devices"]) else None)
            print(f"Command {command} received for {line_code}/{target_device}")
        except (ValueError, UnicodeDecodeError, KeyError, IndexError):
            print(f"Invalid command payload: {message.payload!r}")

    client.on_connect = on_connect
    client.on_message = on_command
    client.connect(BROKER, PORT, 60)
    client.loop_start()
    print(f"Connected to MQTT {BROKER}:{PORT}; simulating {len(LINE_CONFIGS)} production lines")
    started_at = previous_tick = time.time()
    try:
        while True:
            now = time.time()
            elapsed = now - started_at
            for index, (line_code, config) in enumerate(LINE_CONFIGS.items()):
                state = states[line_code]
                auto_running = (state["mode"] == "AUTO" and state["running"] and not state["device_faults"]
                                and not state["interlock"] and state["main_power"])
                running = auto_running or bool(state["jog_device"] and not state["interlock"] and state["main_power"])
                if running:
                    rate_factor = 0.2 if state["mode"] == "MAINTENANCE" else (0.08 if state["mode"] == "MANUAL" else 1.0)
                    state["product_count"] += (now - previous_tick) * config["rate"] * rate_factor
                temperature = 54 + index * 4 + 5 * math.sin(elapsed / 13 + index) + random.uniform(-.7, .7)
                if state["device_faults"]:
                    temperature += 19
                for device_type, device_name in config["devices"]:
                    code = device_code(device_type, line_code)
                    device_running = auto_running or state["jog_device"] == code
                    status = "FAULT" if code in state["device_faults"] else ("RUNNING" if device_running else "STOPPED")
                    metrics = metrics_for(device_type, device_running, elapsed, temperature,
                                          int(state["product_count"]), index)
                    if device_running and state["mode"] != "AUTO":
                        motion_factor = 0.08 if state["mode"] == "MANUAL" else 0.20
                        for metric_key in ("speed", "current", "power"):
                            if metric_key in metrics:
                                metrics[metric_key] = round(metrics[metric_key] * motion_factor, 3)
                    metrics.update({"mode": state["mode"], "faultSource": code in state["device_faults"],
                                    "lineInterlocked": bool(state["device_faults"])})
                    message = telemetry(code, device_type, status, metrics,
                                        line_code=line_code, device_name=device_name)
                    client.publish(f"factory/{line_code}/{code}/telemetry", json.dumps(message), qos=0)
                for device_type, device_name in SAFETY_DEVICES:
                    code = device_code(device_type, line_code)
                    affected_devices = SAFETY_EVENT_DEVICES.get(state["safety_event"], set())
                    if device_type == "SAFETY_PLC" and state["interlock"]:
                        safety_status = "INTERLOCK"
                    elif device_type in affected_devices:
                        safety_status = "ALARM"
                    else:
                        safety_status = "RUNNING"
                    message = telemetry(code, device_type, safety_status, safety_metrics(device_type, state, index),
                                        line_code=line_code, device_name=device_name)
                    client.publish(f"factory/{line_code}/{code}/telemetry", json.dumps(message), qos=0)
            previous_tick = now
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
