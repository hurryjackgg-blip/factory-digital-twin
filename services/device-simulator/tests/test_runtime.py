"""运行时装配测试：不连 MQTT，用替身发布器验证主循环、回执与离线状态。"""
from __future__ import annotations

import pytest

from simulator.config import Settings
from simulator.main import CommandRouter, build_states, process_command, run
from simulator.publisher import SimulatorPublisher


class FakePublisher:
    """实现 main 依赖的最小发布器接口。"""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.command_handler = None
        self.connected = False
        self.shutdown_called = False
        self.published: list[tuple[str, dict, int, bool]] = []

    def connect(self) -> bool:
        self.connected = True
        return True

    def publish_many(self, outgoings) -> int:
        items = list(outgoings)
        for item in items:
            self.published.append((item.topic, item.payload, item.qos, item.retain))
        return len(items)

    def publish_payload(self, topic, payload, *, qos=0, retain=False) -> bool:
        self.published.append((topic, payload, qos, retain))
        return True

    def shutdown(self) -> None:
        self.shutdown_called = True

    def topics(self) -> list[str]:
        return [topic for topic, *_ in self.published]


@pytest.fixture
def settings() -> Settings:
    # heartbeat_seconds=0：每轮都发心跳。Windows 上 time.monotonic() 只有约 15.6ms 粒度，
    # 用 5ms 阈值会让"两轮内是否发过心跳"变成随机结果；这里只验证接线，不验证定时精度。
    return Settings(client_id="test-simulator", tick_seconds=0.01, heartbeat_seconds=0,
                    max_ticks=2, seed=20261015, enabled_lines=("LINE_001",))


def test_run_publishes_telemetry_heartbeat_and_shuts_down(catalog, settings):
    publisher = FakePublisher(settings)
    assert run(settings=settings, catalog=catalog, publisher=publisher,
               install_signal_handlers=False) == 0
    assert publisher.connected is True
    assert publisher.shutdown_called is True
    assert publisher.command_handler is not None
    assert publisher.command_handler.lock is not None, "主循环与指令回调必须共用同一把状态锁"
    assert publisher.topics().count("factory/LINE_001/MOTOR_001/telemetry") == 2
    assert all(topic.startswith("factory/LINE_001/") for topic in publisher.topics()
               if "/telemetry" in topic)
    statuses = [(payload, retain) for topic, payload, _qos, retain in publisher.published
                if topic == settings.status_topic]
    assert statuses, "应当发布模拟器心跳"
    assert all(retain is True for _payload, retain in statuses)
    assert all(payload["online"] is True for payload, _retain in statuses)


def test_run_returns_error_when_the_broker_is_unreachable(catalog, settings):
    class UnreachablePublisher(FakePublisher):
        def connect(self) -> bool:
            return False

    assert run(settings=settings, catalog=catalog, publisher=UnreachablePublisher(settings),
               install_signal_handlers=False) == 1


def test_build_states_keeps_catalog_order_for_partial_selection(catalog, settings):
    states = build_states(catalog, settings, ("LINE_002",))
    assert states["LINE_002"].product_count == 180.0


def test_command_router_publishes_an_ack_for_accepted_commands(catalog, make_states, settings):
    states = make_states(("LINE_001",))
    publisher = FakePublisher(settings)
    router = CommandRouter(catalog, states, publisher, log=lambda *_: None)
    router("LINE_001", "CONVEYOR_001", {"command": "stop"})
    topic, payload, qos, retain = publisher.published[-1]
    assert topic == "factory/LINE_001/CONVEYOR_001/command-ack"
    assert payload["accepted"] is True
    assert payload["code"] == "ACCEPTED"
    assert payload["mode"] == "AUTO"
    assert qos == settings.qos_command_ack
    assert retain is False
    assert states["LINE_001"].running is False


def test_command_router_publishes_an_ack_for_rejected_commands(catalog, make_states, settings):
    states = make_states(("LINE_001",))
    publisher = FakePublisher(settings)
    router = CommandRouter(catalog, states, publisher, log=lambda *_: None)
    router("LINE_001", "MOTOR_001", {"command": "JOG"})
    payload = publisher.published[-1][1]
    assert payload["accepted"] is False
    assert payload["code"] == "MODE_NOT_ALLOWED"
    assert payload["reason"]


def test_command_router_reports_unknown_line_and_bad_payloads(catalog, make_states, settings):
    states = make_states(("LINE_001",))
    publisher = FakePublisher(settings)
    router = CommandRouter(catalog, states, publisher, log=lambda *_: None)

    router("LINE_999", "MOTOR_001", {"command": "STOP"})
    assert publisher.published[-1][1]["code"] == "UNKNOWN_LINE"

    router("LINE_001", "MOTOR_001", {"command": 123})
    assert publisher.published[-1][1]["code"] == "UNKNOWN_COMMAND"

    router("LINE_001", "MOTOR_001", {})
    assert publisher.published[-1][1]["accepted"] is False


def test_process_command_returns_ack_and_acceptance_flag(catalog, make_states):
    states = make_states(("LINE_001",))
    ack, accepted = process_command(catalog, states, "LINE_001", "MOTOR_001",
                                    {"command": "OVERHEAT"}, now=1000.0)
    assert accepted is True
    assert ack["command"] == "OVERHEAT"
    assert states["LINE_001"].overheat_active is True


class FakeMqttClient:
    def __init__(self):
        self.messages: list[tuple[str, str, int, bool]] = []
        self.stopped = False
        self.disconnected = False

    def publish(self, topic, payload, qos=0, retain=False):
        self.messages.append((topic, payload, qos, retain))
        return type("Info", (), {"rc": 0})()

    def loop_stop(self):
        self.stopped = True

    def disconnect(self):
        self.disconnected = True


def test_publisher_shutdown_publishes_offline_status_retained():
    settings = Settings(client_id="test-simulator")
    offline = {"clientId": "test-simulator", "online": False}
    publisher = SimulatorPublisher(settings, offline_payload=offline, log=lambda *_: None)
    client = FakeMqttClient()
    publisher.install(client)

    publisher.shutdown()

    assert client.stopped is True and client.disconnected is True
    topic, payload, qos, retain = client.messages[0]
    assert topic == settings.status_topic
    assert qos == 1 and retain is True
    assert '"online": false' in payload


def test_publisher_counts_failures_when_no_client_is_installed():
    publisher = SimulatorPublisher(Settings(), offline_payload={}, log=lambda *_: None)
    assert publisher.publish_payload("factory/LINE_001/MOTOR_001/telemetry", {}) is False
    assert publisher.failures == 1
