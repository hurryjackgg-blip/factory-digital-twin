"""MQTT 连接封装：启动重试、遗嘱消息、指令订阅和发布计数。

这一层只负责传输，不含业务判断。``main`` 通过 ``on_command`` 回调把解码后的指令
交给状态机处理。
"""
from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterable, Sequence
from typing import Any

try:
    import paho.mqtt.client as mqtt
except ModuleNotFoundError as error:  # pragma: no cover - 仅依赖缺失时触发
    raise ImportError(
        "缺少 paho-mqtt 依赖，设备模拟器无法启动。\n"
        "请先执行：pip install -r services/device-simulator/requirements.txt"
    ) from error

from .config import Settings

CommandHandler = Callable[[str, str, dict[str, Any]], None]


class SimulatorPublisher:
    """MQTT 发布器。

    ``command_handler`` 由 ``main`` 在连接前挂上；本类只做传输，不判断业务。
    测试可以注入自己的实现，只要提供 ``connect()`` / ``publish_many()`` /
    ``publish_payload()`` / ``shutdown()`` / ``settings`` / ``command_handler``。
    """

    def __init__(self, settings: Settings, *, offline_payload: dict[str, Any],
                 log: Callable[[str], None] = print):
        self.settings = settings
        self.offline_payload = offline_payload
        self.log = log
        self.published = 0
        self.failures = 0
        self.subscribed = False
        self.command_handler: CommandHandler | None = None
        self._client: mqtt.Client | None = None

    # ------------------------------------------------------------------ 连接

    def _build_client(self) -> mqtt.Client:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=self.settings.client_id)
        client.will_set(self.settings.status_topic, json.dumps(self.offline_payload, ensure_ascii=False),
                        qos=1, retain=True)
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message
        return client

    def connect(self) -> bool:
        """带重试地连接 broker。返回 False 表示重试次数用尽。"""
        attempt = 0
        while attempt < self.settings.connect_retries:
            attempt += 1
            try:
                client = self._build_client()
                client.connect(self.settings.broker_host, self.settings.broker_port, keepalive=60)
                client.loop_start()
                self._client = client
                return True
            except (OSError, ValueError) as error:
                remaining = self.settings.connect_retries - attempt
                if remaining <= 0:
                    self.log(f"MQTT 连接失败（已重试 {attempt} 次）：{error}")
                    return False
                self.log(f"MQTT 连接 {self.settings.broker_host}:{self.settings.broker_port} 失败：{error}；"
                         f"{self.settings.connect_retry_delay_seconds:.1f}s 后重试（剩余 {remaining} 次）")
                time.sleep(self.settings.connect_retry_delay_seconds)
        return False

    def _on_connect(self, client: mqtt.Client, _userdata, _flags, reason_code, _properties) -> None:
        if reason_code != 0:
            self.log(f"MQTT 连接被拒绝，原因码 {reason_code}")
            return
        result, _message_id = client.subscribe("factory/+/+/command", qos=1)
        if result == mqtt.MQTT_ERR_SUCCESS:
            self.subscribed = True
            self.log(f"MQTT 已连接 {self.settings.broker_host}:{self.settings.broker_port}，"
                     f"客户端编号 {self.settings.client_id}，已订阅 factory/+/+/command")
        else:
            self.subscribed = False
            self.log(f"指令订阅失败，返回码 {result}")

    def _on_disconnect(self, _client, _userdata, _flags, reason_code, _properties) -> None:
        self.subscribed = False
        self.log(f"MQTT 连接断开（原因码 {reason_code}），paho 会自动重连并在重连后重新订阅")

    def _on_message(self, _client, _userdata, message: mqtt.MQTTMessage) -> None:
        parts = (message.topic or "").split("/")
        if len(parts) != 4 or parts[3] != "command":
            return
        try:
            payload = json.loads(message.payload.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self.log(f"指令报文不是合法 JSON，已忽略：{message.payload!r}")
            return
        if not isinstance(payload, dict):
            self.log(f"指令报文必须是 JSON 对象，已忽略：{message.payload!r}")
            return
        if self.command_handler is None:
            self.log("收到指令但尚未挂载处理函数，已忽略")
            return
        try:
            self.command_handler(parts[1], parts[2], payload)
        except Exception as error:  # noqa: BLE001 - 回调在 paho 网络线程里，不能让异常冒泡
            self.log(f"处理指令时发生异常，已忽略该条指令：{error!r}")

    # ------------------------------------------------------------------ 发布

    def publish_payload(self, topic: str, payload: dict[str, Any], *, qos: int = 0,
                        retain: bool = False) -> bool:
        client = self._client
        if client is None:
            self.failures += 1
            return False
        try:
            info = client.publish(topic, json.dumps(payload, ensure_ascii=False), qos=qos, retain=retain)
        except (ValueError, OSError) as error:
            self.failures += 1
            self.log(f"发布 {topic} 失败：{error}")
            return False
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            self.failures += 1
            self.log(f"发布 {topic} 返回错误码 {info.rc}")
            return False
        self.published += 1
        return True

    def publish_many(self, outgoings: Iterable[Any]) -> int:
        """发布一批遥测，返回成功条数。"""
        sent = 0
        for item in outgoings:
            if self.publish_payload(item.topic, item.payload, qos=item.qos, retain=item.retain):
                sent += 1
        return sent

    def shutdown(self) -> None:
        client = self._client
        if client is None:
            return
        try:
            self.publish_payload(self.settings.status_topic, self.offline_payload, qos=1, retain=True)
            time.sleep(0.1)  # 给遗嘱/离线状态一点发送时间
            client.loop_stop()
            client.disconnect()
        except OSError as error:
            self.log(f"关闭 MQTT 连接时出错：{error}")
        finally:
            self._client = None

    # ------------------------------------------------------------- 供测试注入

    def install(self, client: Any) -> None:
        """注入一个替代客户端（测试用）。"""
        self._client = client

    def subscribed_topics(self) -> Sequence[str]:
        return ("factory/+/+/command",) if self.subscribed else ()
