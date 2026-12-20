# 第四阶段协议字段与映射核对报告

核对范围：MQTT 契约、后端模型、前端消费字段、设备目录、控制命令映射、协议网关。
核对依据：以源码为准（非文档），逐项比对模拟器 → 后端 → 前端三方。

## 1. 协议链路

```text
遥测上行：模拟器 / 协议网关 → MQTT telemetry → 后端 → STOMP /topic/telemetry → 前端
控制下行：前端 REST → 后端 → MQTT command → 模拟器状态机 → MQTT command-ack → 后端 → STOMP → 前端
心跳：模拟器 → factory/system/simulator/status（retain + 离线遗嘱，仅运维观察）
```

前端不直连 MQTT，只用 REST + STOMP WebSocket。

## 2. 本次修复的问题

| # | 问题 | 修复内容 | 涉及文件 |
| --- | --- | --- | --- |
| 1 | `durationMs` 无法经 REST 传递，JOG 永远用默认 3 秒 | `DeviceCommand` 增加可选 `durationMs`（`NON_NULL` 序列化），前端 `deviceCommand` 支持可选时长 | `backend/model/DeviceCommand.java`、`web/stores/factory.ts` |
| 2 | `docs/protocols.md` 仍写 Modbus/OPC UA 为占位 | 更新第 8、10 节为实际实现状态（轮询、解码已实现；下行写未实现） | `docs/protocols.md` |
| 3 | 协议网关容器缺映射文件 | Dockerfile 增加 `COPY catalog/protocol-mapping.json` | `deploy/protocol-gateway.Dockerfile` |

## 3. 已确认一致（无需改动）

- 遥测字段契约 `deviceCode / deviceName / deviceType / lineCode / status / metrics / timestamp` 三方一致。
- 后端缺省补全：缺 `lineCode` 补 `LINE_001`，缺 `deviceName` 用 `deviceCode`。
- catalog ↔ seed.sql ↔ 前端设备类型由 `tools/check_device_contract.py` 强制校验。
- 控制命令集（START / STOP / RESET / JOG / OVERHEAT / 模式切换 / 六类安全事件 / SAFETY_RESET）与模拟器状态机、前端入口映射完整。
- 状态优先级 `本机 FAULT → 整线 INTERLOCK → RUNNING / STOPPED` 前后端一致。
- 展示线合并（LINE_001 + LINE_002）与按源产线拆分下发命令的逻辑正确。
- 安全事件与传感器映射、告警规则（温度 ≥ 75℃、FAULT、SAFETY_PLC safetyEvent）一致。

## 4. 遗留事项（后续处理）

| 事项 | 说明 | 建议 |
| --- | --- | --- |
| `sourceProtocol` 字段断层 | 网关产出，后端与前端模型未声明 | 需要追溯数据来源时在 `TelemetryMessage` / `Telemetry` 增加该字段 |
| 模拟器心跳未入业务链路 | 后端未订阅 status 主题，前端"已连接"仅指 STOMP | 需要模拟器在线指示时由后端订阅并转发 |
| 协议网关无下行 | 只有上行采集，无 Modbus 写寄存器 / OPC UA 写节点 | 接真实设备需要控制时补充 |
| MQTT 匿名明文 | `allow_anonymous true`，无认证/TLS | 生产部署改 8883 + 认证（课程设计可保留） |
| 回执无 commandId | 无法严格关联并发请求，后端只存每线最近一条 | 高并发控制场景再考虑加序号 |
| `MqttAdapter` 未入网关入口 | 代码已实现但 `gateway.main` 不创建 | 需要级联 MQTT 时在入口注册 |

## 5. 模型交付后的调整流程

1. 修改 `catalog/device-catalog.json`（唯一权威定义）。
2. 同步 `database/seed.sql` 与前端设备类型/展示线。
3. 跑 `python tools/check_device_contract.py` 校验三方一致。
4. 若新增指标键，确认前端 `metricName` 有中文名（校验脚本会检查）。
5. 涉及真实设备点位时更新 `catalog/protocol-mapping.json`。
