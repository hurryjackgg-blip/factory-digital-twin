"""配置解析测试：默认值、覆盖、非法值回落与区间钳制。"""
from __future__ import annotations

from simulator.config import Settings, load_settings


def test_defaults_are_usable_out_of_the_box():
    settings = load_settings({})
    assert settings.broker_host == "localhost"
    assert settings.broker_port == 1883
    assert settings.tick_seconds == 1.0
    assert settings.jog_duration_ms == 3000
    assert settings.seed is None
    assert settings.enabled_lines == ()
    assert settings.status_topic == "factory/system/simulator/status"


def test_client_id_is_unique_per_process_by_default():
    settings = load_settings({})
    assert settings.client_id.startswith("device-simulator-")
    assert settings.client_id != "device-simulator"


def test_environment_overrides_are_applied():
    settings = load_settings({
        "MQTT_BROKER_HOST": "mosquitto",
        "MQTT_BROKER_PORT": "1884",
        "SIM_TICK_SECONDS": "0.5",
        "SIM_SEED": "42",
        "SIM_LINES": "LINE_002, LINE_003",
        "SIM_CLIENT_ID": "sim-a",
        "SIM_JOG_DURATION_MS": "1500",
        "SIM_MAX_TICKS": "5",
        "SIM_CATALOG_PATH": "catalog/device-catalog.json",
    })
    assert (settings.broker_host, settings.broker_port) == ("mosquitto", 1884)
    assert settings.tick_seconds == 0.5
    assert settings.seed == 42
    assert settings.client_id == "sim-a"
    assert settings.jog_duration_ms == 1500
    assert settings.max_ticks == 5
    assert settings.catalog_path == "catalog/device-catalog.json"
    assert settings.lines_to_run(("LINE_001", "LINE_002", "LINE_003")) == ("LINE_002", "LINE_003")


def test_invalid_values_fall_back_to_defaults():
    settings = load_settings({"SIM_TICK_SECONDS": "abc", "SIM_SEED": "xyz", "MQTT_BROKER_PORT": ""})
    assert settings.tick_seconds == 1.0
    assert settings.seed is None
    assert settings.broker_port == 1883


def test_out_of_range_values_are_clamped():
    settings = load_settings({"SIM_TICK_SECONDS": "0", "SIM_JOG_DURATION_MS": "1", "SIM_QOS_TELEMETRY": "9"})
    assert settings.tick_seconds == 0.1
    assert settings.jog_duration_ms == 200
    assert settings.qos_telemetry == 2


def test_lines_to_run_keeps_catalog_order_and_drops_unknown_codes():
    assert load_settings({}).lines_to_run(("LINE_003", "LINE_001")) == ("LINE_003", "LINE_001")
    assert Settings(enabled_lines=("LINE_009",)).lines_to_run(("LINE_001",)) == ()
