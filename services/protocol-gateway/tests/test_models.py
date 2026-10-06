import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from gateway.models import NormalizedTelemetry


def test_normalized_telemetry_contract():
    result = NormalizedTelemetry("TEMP_001", "TEMPERATURE_SENSOR", "RUNNING", {"value": 62}, "MQTT").to_dict()
    assert result["deviceCode"] == "TEMP_001"
    assert result["sourceProtocol"] == "MQTT"
    assert result["metrics"]["value"] == 62
