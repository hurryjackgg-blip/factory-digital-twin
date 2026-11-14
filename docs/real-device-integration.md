# 对接真实设备方案

本文说明如何让现有系统（设备模拟器 → MQTT → 后端 → 前端）在保留现有链路的前提下，
接入**真实工业设备**。协议选型的结论见 `docs/protocols.md`，本文聚焦"怎么落地"。

## 1. 目标与范围

- **目标**：用真实设备替代（或并行替换）`services/device-simulator` 的模拟数据，让后端、前端无需改动即可看到真实数据。
- **范围**：现场协议采集（Modbus TCP / OPC UA）→ 统一数据模型 → MQTT 上送。安全设备只采集、不控制。
- **非目标**：不改后端数据模型、不改前端；不实现运动控制闭环（本阶段只做"读"）。

## 2. 现状盘点

| 模块 | 现状 |
| --- | --- |
| `catalog/device-catalog.json` | 设备唯一权威定义（12 工序 + 20 安全设备） |
| `services/device-simulator` | 用随机数模拟 32 台设备，发布 MQTT，闭环已打通 |
| `services/protocol-gateway` | 只有 `MqttAdapter` 实现；`OpcUaAdapter`/`ModbusTcpAdapter` 是占位（抛 `NotImplementedError`） |
| 依赖 | `requirements.txt` 已含 `pymodbus==3.7.4`、`asyncua==1.1.5` |
| `gateway/models.py` | `NormalizedTelemetry` 已含 `source_protocol` 字段 |

结论：**后端和前端已经为真实设备准备好了**，缺口只在协议网关这一层。

## 3. 总体架构

```text
现场设备                        协议网关(protocol-gateway)                 平台
变频器/仪表/IO-Link 主站 ──Modbus TCP(502)──┐
PLC / 机器人 / 视觉 ─────OPC UA(4840)───────┤ 采集 → NormalizedTelemetry → MQTT → backend → 前端
安全 PLC 诊断口 ──────────OPC UA / Modbus ──┘        (sourceProtocol 标记)
```

关键设计：

1. **统一数据模型**：任何协议采集后都转成 `NormalizedTelemetry`（`deviceCode / deviceType / status / metrics / sourceProtocol / timestamp`）。后端只认这个模型，因此接新协议不改业务。
2. **点位配置化**：新增 `catalog/protocol-mapping.json`，把"设备 → 协议 → 地址/节点 → 指标名 → 换算"全部写成配置，网关按配置采集，代码不写死任何点位。
3. **双模运行**：真实网关和模拟器可并存（都发 MQTT），按设备码区分来源，便于灰度切换与对比。
4. **只读优先**：先只实现"读遥测"，命令下发（写寄存器 / 调方法）作为第二阶段。

## 4. 分阶段实施计划

| 阶段 | 内容 | 交付物 | 验收标准 |
| --- | --- | --- | --- |
| 0 | 点位配置化 | `catalog/protocol-mapping.json` + `gateway/config.py` | 配置可加载、校验通过 |
| 1 | Modbus TCP 适配器 | `ModbusTcpAdapter` | 能轮询本地 Modbus 服务器，产出 `NormalizedTelemetry` |
| 2 | OPC UA 适配器 | `OpcUaAdapter` | 能读取本地 OPC UA 服务器节点值 |
| 3 | 网关编排 | `main.py` 多适配器 + MQTT 上送 | 网关把两类数据统一发到 `factory/.../telemetry` |
| 4 | 本地联调 | 用 `pymodbus.server` / 自建 OPC UA 服务器模拟 | 前端能显示网关送出的数据 |
| 5 | 真实设备接入 | 按设备手册填真实地址 | 逐台切换，数据与现场一致 |

## 5. 点位映射（示例，地址以设备手册为准）

### 5.1 Modbus TCP（保持寄存器，功能码 03）

| 设备 | 指标 | 寄存器偏移 | 类型 | 比例 | 说明 |
| --- | --- | --- | --- | --- | --- |
| FEEDER_001 | speed | 0 | uint16 | 0.1 | 取料速度 |
| | detected | 1 | uint16 | 1 | 料到位（实际多为 DI，可改由 PLC 汇总） |
| CONVEYOR_001 | speed | 0 | uint16 | 0.01 | 线速度 m/s |
| | productCount | 2 | uint32 | 1 | 累计计数（两个寄存器） |
| | cycleTime | 4 | uint16 | 0.01 | 节拍 s |
| MOTOR_001 | speed | 0 | uint16 | 1 | 运行频率换算转速 |
| | current | 1 | uint16 | 0.01 | 输出电流 A |
| | temperature | 2 | int16 | 0.1 | 绕组温度 ℃ |
| | power | 3 | uint16 | 0.01 | 功率 kW |
| WEIGH_002 | weight | 0 | float32 | 1 | 重量 kg（两个寄存器，大端） |
| | passRate | 2 | uint16 | 1 | 合格率 % |
| POWER_MONITOR_001 | voltage | 0 | uint16 | 0.1 | 电压 V |
| | frequency | 1 | uint16 | 0.01 | 频率 Hz |

### 5.2 OPC UA（订阅节点，按模型资产码命名）

| 设备 | 指标 | 节点 ID 示例 |
| --- | --- | --- |
| ROBOT_001（模型资产 PRESS_001） | cycleTime | `ns=2;s=LINE_001.PRESS_001.CycleTime` |
| | pressure | `ns=2;s=LINE_001.PRESS_001.Pressure` |
| VISION_001 | passRate | `ns=2;s=LINE_001.VISION_001.PassRate` |
| | detected | `ns=2;s=LINE_001.VISION_001.Detected` |
| SAFETY_PLC_001（模型资产 PLC_001） | interlockActive | `ns=2;s=LINE_001.PLC_001.InterlockActive` |
| | mode / mainPower / safetyEvent / priority | `ns=2;s=LINE_001.PLC_001.*` |

设备码与模型资产码的对应关系见 `catalog/model-mapping.json`；点位配置同时写
`device_code`（平台设备码）与 `model_code`（模型资产码），网关不需要硬编码别名。

## 6. 配置结构（`catalog/protocol-mapping.json`）

```json
{
  "version": 2,
  "modelMapping": "catalog/model-mapping.json",
  "adapters": [
    {
      "name": "modbus-line1",
      "protocol": "modbus_tcp",
      "host": "127.0.0.1",
      "port": 502,
      "poll_seconds": 1.0,
      "devices": [
        {
          "device_code": "MOTOR_001",
          "model_code": "MOTOR_001",
          "device_type": "MOTOR",
          "line_code": "LINE_001",
          "device_name": "压印驱动电机",
          "unit_id": 3,
          "points": [
            {"metric": "speed", "address": 0, "type": "uint16", "scale": 1.0},
            {"metric": "current", "address": 1, "type": "uint16", "scale": 0.01}
          ]
        }
      ]
    },
    {
      "name": "opcua-press",
      "protocol": "opc_ua",
      "url": "opc.tcp://127.0.0.1:4840",
      "poll_seconds": 0.5,
      "devices": [
        {
          "device_code": "ROBOT_001",
          "model_code": "PRESS_001",
          "device_type": "ROBOT",
          "line_code": "LINE_001",
          "device_name": "压印成型单元",
          "points": [
            {"metric": "cycleTime", "node": "ns=2;s=LINE_001.PRESS_001.CycleTime"}
          ]
        }
      ]
    }
  ]
}
```

## 7. 依赖

已在 `services/protocol-gateway/requirements.txt` 中，无需新装：

- `pymodbus==3.7.4`：Modbus TCP 客户端 / 本地测试服务器
- `asyncua==1.1.5`：OPC UA 客户端 / 本地测试服务器
- `paho-mqtt==2.1.0`：北向 MQTT 上送

## 8. 测试与验收

1. **Modbus 联调**：`pymodbus.server` 起一个本地 Modbus 服务器 + 一份寄存器数据，验证 `ModbusTcpAdapter` 能读出正确值。
2. **OPC UA 联调**：`asyncua` 起一个本地 OPC UA 服务器 + 节点，验证 `OpcUaAdapter` 能读到节点值。
3. **端到端**：网关把数据发到 `factory/{line}/{device}/telemetry`，确认后端入库、前端能显示，且 `sourceProtocol` 分别显示 `MODBUS_TCP` / `OPC_UA`。
4. **对比**：真实网关数据与模拟器数据按设备码并存时，前端不混淆。

## 9. 风险与注意

1. **寄存器/节点地址以设备手册为准**：本方案中的地址是占位示例，接真实设备前必须核对。
2. **单位与比例**：Modbus 原始值多为定点数（如 `×0.1`），换算错误会导致数据放大/缩小 10 倍，必须逐点确认。
3. **字节序**：float32 双寄存器有大端（ABCD）与小端（DCBA）之分，接真实仪表时需按手册选择。
4. **采样周期**：轮询过快会加重设备负担；建议 0.5–1 s，视觉/称重可按事件。
5. **断线重连**：适配器必须处理设备离线、超时、重连，不能因一台设备挂掉导致整个网关崩溃。
6. **安全设备只读**：安全光栅、漏电保护等一律硬接线进安全回路，网络侧只读状态，绝不下发控制。
7. **时钟同步**：多协议时间戳对齐需 NTP，报文统一 UTC。
8. **网络隔离**：现场网络与办公网隔离，网关放在边缘侧，减少延迟与攻击面。
