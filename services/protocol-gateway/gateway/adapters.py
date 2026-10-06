"""Industrial protocol adapter skeleton.

The business service consumes NormalizedTelemetry only. New protocol adapters
can therefore be added without changing the backend data model.
"""
from abc import ABC, abstractmethod
from collections.abc import Callable

from .models import NormalizedTelemetry


class ProtocolAdapter(ABC):
    @abstractmethod
    async def start(self, on_data: Callable[[NormalizedTelemetry], None]) -> None: ...

    @abstractmethod
    async def stop(self) -> None: ...


class MqttAdapter(ProtocolAdapter):
    """MQTT is implemented by the device simulator/backend in this project.

    This adapter is kept as the gateway extension point for deployments where
    protocol conversion is separated from the Spring Boot service.
    """
    def __init__(self, broker: str, topic: str):
        self.broker, self.topic = broker, topic
        self._client = None

    async def start(self, on_data):
        import json
        import paho.mqtt.client as mqtt
        from urllib.parse import urlparse
        parsed = urlparse(self.broker)
        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="protocol-gateway")

        def on_message(_client, _userdata, message):
            payload = json.loads(message.payload.decode("utf-8"))
            on_data(NormalizedTelemetry(payload["deviceCode"], payload.get("deviceType", "UNKNOWN"),
                                         payload.get("status", "UNKNOWN"), payload.get("metrics", {}), "MQTT",
                                         payload.get("timestamp")))
        self._client.on_message = on_message
        self._client.connect(parsed.hostname or "localhost", parsed.port or 1883, 60)
        self._client.subscribe(self.topic)
        self._client.loop_start()

    async def stop(self):
        if self._client:
            self._client.loop_stop(); self._client.disconnect()


class OpcUaAdapter(ProtocolAdapter):
    async def start(self, on_data):
        raise NotImplementedError("Install asyncua and configure OPC UA node mappings")

    async def stop(self):
        return None


class ModbusTcpAdapter(ProtocolAdapter):
    async def start(self, on_data):
        raise NotImplementedError("Install pymodbus and configure register mappings")

    async def stop(self):
        return None
