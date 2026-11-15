import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from simulator.payload import command_ack, simulator_status, telemetry


def test_telemetry_payload_is_json_serializable():
    payload = telemetry("MOTOR_001", "MOTOR", "RUNNING", {"temperature": 60.0})
    assert payload["deviceCode"] == "MOTOR_001"
    assert payload["status"] == "RUNNING"
    assert json.loads(json.dumps(payload))["metrics"]["temperature"] == 60.0


def test_telemetry_exposes_the_documented_contract_fields():
    payload = telemetry("MOTOR_001", "MOTOR", "RUNNING", {}, line_code="LINE_001", device_name="压印驱动电机")
    assert set(payload) == {"deviceCode", "deviceName", "deviceType", "lineCode", "status", "metrics", "timestamp"}
    assert payload["deviceName"] == "压印驱动电机"
    assert payload["lineCode"] == "LINE_001"
    assert payload["timestamp"].endswith("+00:00")


def test_telemetry_falls_back_to_device_code_as_name():
    assert telemetry("MOTOR_001", "MOTOR", "STOPPED", {})["deviceName"] == "MOTOR_001"


def test_command_ack_payload_shape():
    ack = command_ack("LINE_001", "CONVEYOR_001", "START", False, "FAULT_PRESENT",
                      "存在未复位故障：MOTOR_001", "AUTO", timestamp="2026-10-15T02:00:00+00:00")
    assert ack == {
        "lineCode": "LINE_001",
        "deviceCode": "CONVEYOR_001",
        "command": "START",
        "accepted": False,
        "code": "FAULT_PRESENT",
        "reason": "存在未复位故障：MOTOR_001",
        "mode": "AUTO",
        "timestamp": "2026-10-15T02:00:00+00:00",
    }
    assert json.loads(json.dumps(ack, ensure_ascii=False))["reason"].startswith("存在未复位故障")


def test_command_ack_always_carries_a_reason():
    ack = command_ack("LINE_002", "MOTOR_002", "JOG", False, "MODE_NOT_ALLOWED", "点动仅在手动或检修模式下可用", "AUTO")
    assert ack["reason"] and ack["accepted"] is False


def test_simulator_status_reports_counts_and_throughput():
    payload = simulator_status("device-simulator-1", True, ("LINE_001", "LINE_002"), 12, 20, 1.0)
    assert payload["online"] is True
    assert payload["lineCodes"] == ["LINE_001", "LINE_002"]
    assert payload["telemetryPerSecond"] == 32
    assert json.loads(json.dumps(payload))["clientId"] == "device-simulator-1"


def test_simulator_status_supports_offline_last_will():
    payload = simulator_status("device-simulator-1", False, ("LINE_001",), 6, 10, 1.0)
    assert payload["online"] is False
