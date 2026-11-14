"""协议网关入口：按配置启动多个协议适配器，统一上送到 MQTT。"""
import asyncio
import json
import os

from .adapters import ModbusTcpAdapter, OpcUaAdapter
from .config import DeviceMapping, MappingConfig
from .models import NormalizedTelemetry


def build_adapter(cfg):
    if cfg.protocol == "modbus_tcp":
        return ModbusTcpAdapter(cfg)
    if cfg.protocol == "opc_ua":
        return OpcUaAdapter(cfg)
    raise ValueError(f"unsupported protocol: {cfg.protocol}")


class MqttSink:
    """把 NormalizedTelemetry 发布到 factory/{line}/{device}/telemetry。

    点位映射里的 line_code / device_name 在这里补齐，避免上送只有设备码、
    前端与后端再从别处二次映射。model_code 只用于点位配置溯源，不进入报文。
    """

    def __init__(self, broker: str, devices: dict[str, DeviceMapping]):
        self.broker = broker
        self.devices = devices
        self._client = None

    def start(self):
        import paho.mqtt.client as mqtt
        from urllib.parse import urlparse
        parsed = urlparse(self.broker)
        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="protocol-gateway-sink")
        self._client.connect(parsed.hostname or "localhost", parsed.port or 1883, 60)
        self._client.loop_start()

    def build_payload(self, data: NormalizedTelemetry) -> dict:
        """补齐 lineCode / deviceName，字段与模拟器、后端的遥测契约一致。"""
        device = self.devices.get(data.device_code)
        payload = data.to_dict()
        payload["lineCode"] = (device.line_code if device else None) or "LINE_001"
        payload["deviceName"] = (device.device_name if device else None) or data.device_code
        return payload

    def on_data(self, data: NormalizedTelemetry):
        payload = self.build_payload(data)
        if self._client is None:
            print(payload, flush=True)
            return
        self._client.publish(f"factory/{payload['lineCode']}/{data.device_code}/telemetry",
                             json.dumps(payload, ensure_ascii=False), qos=0)

    def stop(self):
        if self._client:
            self._client.loop_stop()
            self._client.disconnect()


async def main():
    mapping_path = os.getenv("PROTOCOL_MAPPING", "catalog/protocol-mapping.json")
    config = MappingConfig.load(mapping_path)
    devices = {d.device_code: d for a in config.adapters for d in a.devices}

    sink = MqttSink(os.getenv("MQTT_BROKER", "mqtt://localhost:1883"), devices)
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
