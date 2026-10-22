"""Minimal MQTT 3.1.1 client fallback for local simulator runs."""
from __future__ import annotations

import socket
import struct
import threading

MQTT_ERR_SUCCESS = 0


class CallbackAPIVersion:
    VERSION2 = 2


class _PublishInfo:
    rc = MQTT_ERR_SUCCESS

    def wait_for_publish(self, timeout=None):
        return None


def _encode_length(value: int) -> bytes:
    result = bytearray()
    while True:
        digit = value % 128
        value //= 128
        if value:
            digit |= 128
        result.append(digit)
        if not value:
            return bytes(result)


def _read_length(sock: socket.socket) -> int:
    value = 0
    multiplier = 1
    while True:
        raw = sock.recv(1)
        if not raw:
            raise ConnectionError("MQTT connection closed")
        digit = raw[0]
        value += (digit & 127) * multiplier
        if not digit & 128:
            return value
        multiplier *= 128


class Client:
    def __init__(self, _callback_api_version=2, client_id="", **_kwargs):
        self.client_id = client_id or "simulator"
        self.on_connect = None
        self.on_disconnect = None
        self.on_message = None
        self._sock = None
        self._stop = threading.Event()
        self._thread = None
        self._lock = threading.Lock()

    def will_set(self, *_args, **_kwargs):
        return None

    def connect(self, host, port=1883, keepalive=60):
        self._sock = socket.create_connection((host, port), timeout=10)
        self._sock.settimeout(1)
        client_id = self.client_id.encode()
        variable = struct.pack("!H4sBBH", 4, b"MQTT", 4, 2, keepalive)
        payload = struct.pack("!H", len(client_id)) + client_id
        packet = b"\x10" + _encode_length(len(variable) + len(payload)) + variable + payload
        self._sock.sendall(packet)
        if self._sock.recv(1) != b"\x20":
            raise ConnectionError("Invalid MQTT CONNACK")
        if _read_length(self._sock) != 2 or self._sock.recv(2)[1] != 0:
            raise ConnectionError("MQTT connection refused")

    def subscribe(self, topic, qos=0):
        payload = struct.pack("!H", 1) + struct.pack("!H", len(topic.encode())) + topic.encode() + bytes([qos])
        with self._lock:
            self._sock.sendall(b"\x82" + _encode_length(len(payload)) + payload)
        return MQTT_ERR_SUCCESS, 1

    def publish(self, topic, payload, qos=0, retain=False):
        topic_bytes = topic.encode()
        data = payload if isinstance(payload, bytes) else str(payload).encode()
        body = struct.pack("!H", len(topic_bytes)) + topic_bytes + data
        flags = 1 if retain else 0
        with self._lock:
            self._sock.sendall(bytes([0x30 | flags]) + _encode_length(len(body)) + body)
        return _PublishInfo()

    def loop_start(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        if self.on_connect:
            self.on_connect(self, None, {}, 0, None)

    def _loop(self):
        while not self._stop.is_set() and self._sock:
            try:
                header = self._sock.recv(1)
                if not header:
                    break
                packet_type = header[0] >> 4
                flags = header[0] & 0x0F
                length = _read_length(self._sock)
                body = b""
                while len(body) < length:
                    chunk = self._sock.recv(length - len(body))
                    if not chunk:
                        return
                    body += chunk
                if packet_type == 3 and len(body) >= 2:
                    topic_length = struct.unpack("!H", body[:2])[0]
                    topic = body[2:2 + topic_length].decode()
                    payload_offset = 2 + topic_length
                    # QoS 1/2 PUBLISH packets carry a two-byte packet id
                    # between the topic and application payload.
                    if ((flags >> 1) & 0x03) > 0:
                        payload_offset += 2
                    payload = body[payload_offset:]
                    message = type("MQTTMessage", (), {"topic": topic, "payload": payload})()
                    if self.on_message:
                        self.on_message(self, None, message)
            except socket.timeout:
                continue
            except (OSError, ConnectionError):
                break

    def loop_stop(self):
        self._stop.set()
        if self._thread and self._thread is not threading.current_thread():
            self._thread.join(timeout=2)

    def disconnect(self):
        self._stop.set()
        if self._sock:
            try:
                self._sock.sendall(b"\xe0\x00")
            except OSError:
                pass
            self._sock.close()
            self._sock = None
