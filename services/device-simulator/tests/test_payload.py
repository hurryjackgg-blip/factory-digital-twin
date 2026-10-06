import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from simulator.payload import telemetry


def test_telemetry_payload_is_json_serializable():
    payload = telemetry("MOTOR_001", "MOTOR", "RUNNING", {"temperature": 60.0})
    assert payload["deviceCode"] == "MOTOR_001"
    assert payload["status"] == "RUNNING"
    assert json.loads(json.dumps(payload))["metrics"]["temperature"] == 60.0
