import asyncio
import os

from .adapters import MqttAdapter


async def main():
    adapter = MqttAdapter(os.getenv("MQTT_BROKER", "mqtt://localhost:1883"),
                          os.getenv("MQTT_TOPIC", "factory/+/+/telemetry"))
    await adapter.start(lambda data: print(data.to_dict(), flush=True))
    try:
        await asyncio.Event().wait()
    finally:
        await adapter.stop()


if __name__ == "__main__":
    asyncio.run(main())
