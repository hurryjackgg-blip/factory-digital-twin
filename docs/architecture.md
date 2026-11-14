# 系统架构

## 当前业务闭环

1. `services/device-simulator` 为两条源产线、12 台工序设备（另有每线 10 台安全设备）生成遥测数据。
2. 数据发送到 MQTT topic `factory/+/+/telemetry`。
3. `services/backend` 订阅 MQTT，标准化消息并保存最近一条数据。
4. 后端通过 REST 提供设备查询，通过 WebSocket 广播 `telemetry` 事件。
5. `apps/web` 用多页面工作台展示生产总览、产线、设备、三维孪生、告警和统计分析。
6. Three.js 场景通过 `catalog/model-mapping.json` 把模型资产码映射到设备编号，实时驱动颜色、动画和设备详情。
7. 前端控制命令经 REST、后端 MQTT Publisher、模拟器执行，再由模拟器发布 `command-ack`
   回执，后端转发到 WebSocket `/topic/command-ack`，前端提示"已执行/被拒绝及原因"。
8. 告警规则在 `TelemetryService` 中执行，告警记录保存到 `alarm_record`。
9. `TelemetryController` 提供历史遥测查询，`AlarmController` 提供告警查询和确认。
10. `services/protocol-gateway` 通过统一数据模型隔离 MQTT、OPC UA、Modbus TCP 协议差异，
    点位映射见 `catalog/protocol-mapping.json`。
11. 模拟器每 10 秒发布 retain 心跳与离线遗嘱到 `factory/system/simulator/status`；
    前端同时按 8 秒遥测超时把设备标记为 `OFFLINE`，避免链路中断后界面停留在"运行中"。
12. 设备状态语义：`RUNNING` / `STOPPED` / `FAULT`（单机故障）/ `ALARM`（安全传感器动作）/
    `INTERLOCK`（安全联锁导致停机）/ `OFFLINE`（遥测超时）。
13. `catalog/device-catalog.json` 是产线与设备的唯一权威定义，`database/seed.sql`、
    前端 `factory.ts`、模型映射与协议点位中的副本由 `tools/check_device_contract.py`
    在 CI 中校验一致性。

## 设计原则

- 设备编号是前后端、模拟器、模型节点之间的唯一关联键。
- 模拟器的业务逻辑（状态机、指标、遥测组装）是不依赖 MQTT 的纯函数，时间由调用方注入，
  因此可以在没有 broker 的环境里完整测试。
- 协议接入与业务处理分离，后续可增加 OPC UA、Modbus TCP 适配器，各类设备的协议选型见 `docs/protocols.md`。
- 演示登录只承担课程设计入口，生产级认证授权作为明确的后续扩展项。
