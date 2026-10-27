"""Industrial protocol adapters.

Business service consumes NormalizedTelemetry only. Each adapter polls a field
protocol (Modbus TCP / OPC UA) and normalizes readings to NormalizedTelemetry.
Point mappings come from config (see gateway/config.py), not hard-coded here.
"""
from __future__ import annotations

import asyncio
import logging
import struct
from abc import ABC, abstractmethod
from collections.abc import Callable

from .config import AdapterConfig
from .models import NormalizedTelemetry

log = logging.getLogger("protocol-gateway")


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


# ---------------------------------------------------------------------------
# Modbus 解码辅助
# ---------------------------------------------------------------------------

def _regs_needed(ptype: str) -> int:
    return 2 if ptype in ("float32", "uint32") else 1


def _decode(regs: list[int], ptype: str) -> float | int:
    if ptype == "uint16":
        return regs[0]
    if ptype == "int16":
        v = regs[0]
        return v - 65536 if v >= 32768 else v
    if ptype == "uint32":
        return (regs[0] << 16) | regs[1]
    if ptype == "float32":
        return struct.unpack(">f", struct.pack(">HH", regs[0], regs[1]))[0]
    raise ValueError(f"unsupported modbus type: {ptype}")


class ModbusTcpAdapter(ProtocolAdapter):
    """轮询 Modbus TCP 保持寄存器，按配置解码为 NormalizedTelemetry。"""

    def __init__(self, cfg: AdapterConfig):
        self.cfg = cfg
        self._client = None
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()

    async def start(self, on_data):
        from pymodbus.client import AsyncModbusTcpClient
        host = self.cfg.host or "127.0.0.1"
        port = self.cfg.port or 502
        self._client = AsyncModbusTcpClient(host, port=port)
        await self._client.connect()
        self._stop.clear()
        self._task = asyncio.create_task(self._poll_loop(on_data))
        log.info("modbus adapter %s connected to %s:%s", self.cfg.name, host, port)

    async def _poll_loop(self, on_data):
        while not self._stop.is_set():
            for dev in self.cfg.devices:
                await self._poll_device(dev, on_data)
            await asyncio.sleep(self.cfg.poll_seconds)

    async def _poll_device(self, dev, on_data):
        points = sorted(dev.points, key=lambda p: p.address)
        if not points:
            return
        start = points[0].address
        end = max(p.address + _regs_needed(p.type) for p in points)
        try:
            rr = await self._client.read_holding_registers(start, end - start, slave=dev.unit_id)
            if rr.isError():
                raise RuntimeError(str(rr))
            regs = rr.registers
            metrics = {}
            for p in points:
                off = p.address - start
                raw = regs[off:off + _regs_needed(p.type)]
                metrics[p.metric] = round(_decode(raw, p.type) * p.scale, 4)
            on_data(NormalizedTelemetry(dev.device_code, dev.device_type, "RUNNING", metrics, "MODBUS_TCP"))
        except Exception as exc:
            log.warning("modbus %s/%s read failed: %s", self.cfg.name, dev.device_code, exc)
            on_data(NormalizedTelemetry(dev.device_code, dev.device_type, "OFFLINE", {}, "MODBUS_TCP"))

    async def stop(self):
        self._stop.set()
        if self._task:
            await self._task
        if self._client:
            self._client.close()


class OpcUaAdapter(ProtocolAdapter):
    """读取 OPC UA 节点值，映射为 NormalizedTelemetry。"""

    def __init__(self, cfg: AdapterConfig):
        self.cfg = cfg
        self._client = None
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()

    async def start(self, on_data):
        from asyncua import Client
        self._client = Client(self.cfg.url)
        await self._client.connect()
        self._stop.clear()
        self._task = asyncio.create_task(self._poll_loop(on_data))
        log.info("opcua adapter %s connected to %s", self.cfg.name, self.cfg.url)

    async def _poll_loop(self, on_data):
        while not self._stop.is_set():
            for dev in self.cfg.devices:
                await self._poll_device(dev, on_data)
            await asyncio.sleep(self.cfg.poll_seconds)

    async def _poll_device(self, dev, on_data):
        metrics = {}
        try:
            for p in dev.points:
                node = self._client.get_node(p.node)
                metrics[p.metric] = await node.read_value()
            on_data(NormalizedTelemetry(dev.device_code, dev.device_type, "RUNNING", metrics, "OPC_UA"))
        except Exception as exc:
            log.warning("opcua %s/%s read failed: %s", self.cfg.name, dev.device_code, exc)
            on_data(NormalizedTelemetry(dev.device_code, dev.device_type, "OFFLINE", {}, "OPC_UA"))

    async def stop(self):
        self._stop.set()
        if self._task:
            await self._task
        if self._client:
            await self._client.disconnect()
