# 系统架构

## 当前业务闭环

1. `services/device-simulator` 为三条产线、18 台设备生成遥测数据。
2. 数据发送到 MQTT topic `factory/+/+/telemetry`。
3. `services/backend` 订阅 MQTT，标准化消息并保存最近一条数据。
4. 后端通过 REST 提供设备查询，通过 WebSocket 广播 `telemetry` 事件。
5. `apps/web` 用多页面工作台展示生产总览、产线、设备、三维孪生、告警和统计分析。
6. Three.js 场景把设备编号映射到模型节点，实时驱动颜色、动画和设备详情。
7. 前端控制命令经 REST、后端 MQTT Publisher、模拟器、遥测回传形成闭环。
8. 告警规则在 `TelemetryService` 中执行，告警记录保存到 `alarm_record`。
9. `TelemetryController` 提供历史遥测查询，`AlarmController` 提供告警查询和确认。
10. `services/protocol-gateway` 通过统一数据模型隔离 MQTT、OPC UA、Modbus TCP 协议差异。

## 设计原则

- 设备编号是前后端、模拟器、模型节点之间的唯一关联键。
- 协议接入与业务处理分离，后续可增加 OPC UA、Modbus TCP 适配器。
- 演示登录只承担课程设计入口，生产级认证授权作为明确的后续扩展项。
