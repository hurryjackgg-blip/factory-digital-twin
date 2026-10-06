# Protocol Gateway

协议网关定义统一的 `NormalizedTelemetry` 数据格式，并提供三类适配器：

- `MqttAdapter`：当前可直接运行，订阅 `factory/+/+/telemetry`
- `OpcUaAdapter`：预留 OPC UA 节点读取位置
- `ModbusTcpAdapter`：预留寄存器读取位置

协议层只负责连接、读取和转换，不包含设备业务规则。这样后端告警、历史数据和三维展示不需要关心原始协议差异。

启动：

```powershell
pip install -r requirements.txt
python -m gateway.main
```
