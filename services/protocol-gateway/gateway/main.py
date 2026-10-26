"""协议网关入口：按配置启动多个协议适配器，统一上送到 MQTT。"""
import asyncio
import json
import os

from .adapters import ModbusTcpAdapter, OpcUaAdapter
from .config import MappingConfig
from .models import NormalizedTelemetry


def build_adapter(cfg):
    if cfg.protocol == "modbus_tcp":
        return ModbusTcpAdapter(cfg)
    if cfg.protocol == "opc_ua":
        return OpcUaAdapter(cfg)
    raise ValueError(f"unsupported protocol: {cfg.protocol}")


class MqttSink:
    """把 NormalizedTelemetry 发布到 factory/{line}/{device}/telemetry。"""

    def __init__(self, broker: str, line_lookup: dict[str, str]):
        self.broker = broker
        self.line_lookup = line_lookup
        self._client = None

    def start(self):
        import paho.mqtt.client as mqtt
        from urllib.parse import urlparse
        parsed = urlparse(self.broker)
        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="protocol-gateway-sink")
        self._client.connect(parsed.hostname or "localhost", parsed.port or 1883, 60)
        self._client.loop_start()

    def on_data(self, data: NormalizedTelemetry):
        if self._client is None:
            print(data.to_dict(), flush=True)
            return
        line = self.line_lookup.get(data.device_code, "LINE_001")
        payload = data.to_dict()
        payload["lineCode"] = line
        payload["deviceName"] = data.device_code
        self._client.publish(f"factory/{line}/{data.device_code}/telemetry",
                             json.dumps(payload, ensure_ascii=False), qos=0)

    def stop(self):
        if self._client:
            self._client.loop_stop()
            self._client.disconnect()


async def main():
    mapping_path = os.getenv("PROTOCOL_MAPPING", "catalog/protocol-mapping.json")
    config = MappingConfig.load(mapping_path)
    line_lookup = {d.device_code: d.line_code or "LINE_001"
                   for a in config.adapters for d in a.devices}

    sink = MqttSink(os.getenv("MQTT_BROKER", "mqtt://localhost:1883"), line_lookup)
    sink.start()

    adapters = [build_adapter(cfg) for cfg in config.adapters]
    for adapter in adapters:
        await adapter.start(sink.on_data)

    try:
        await asyncio.Event().wait()
    finally:
        for adapter in adapters:
            await adapter.stop()
        sink.stop()


if __name__ == "__main__":
    asyncio.run(main())
