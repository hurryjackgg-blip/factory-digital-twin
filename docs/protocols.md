# 设备通信协议说明

本文依据 `services/device-simulator` 实际模拟的设备（`catalog/device-catalog.json` 为唯一权威定义）
确定现场层、边缘层、平台层使用的通信协议，并给出与现有代码的对应关系、点位映射和待补齐项。

## 1. 结论

```text
现场设备                 边缘采集                          平台
变频器/仪表/传感器        Modbus RTU（RS-485）  ┐
PLC/机器人/视觉           OPC UA（4840）        ├─ protocol-gateway ─→ MQTT 3.1.1 ─→ backend
远程 IO/IO-Link 主站      Modbus TCP（502）     ┘    NormalizedTelemetry      JSON / topic
安全回路                  硬接线（双通道）──────→ 安全 PLC 诊断口（Modbus TCP / OPC UA）
```

- **简单设备走 Modbus**：变频器、称重仪表、多功能电表、温感/气体变送器。成本低、国产设备默认支持。
- **复杂设备走 OPC UA**：PLC、六轴机器人、视觉软件。语义完整，支持订阅与历史数据。
- **安全功能不走网络下发**：安全光栅、急停、漏电保护必须硬接线进安全回路（双通道、Cat.4/PL e）。
  网络只用于读取状态和诊断，不能作为停机手段。
- **平台层统一 MQTT + JSON**：模拟器、后端、前端已按此契约运行，新增协议只改适配器，不改业务模型。

## 2. 模拟设备清单

### 2.1 工序设备（2 条源产线 × 6 台 = 12 台）

| 产线 | 设备编号 | 设备名称 | 类型 | 模拟指标 |
| --- | --- | --- | --- | --- |
| LINE_001 压印段 | FEEDER_001 | 压印上料机 | FEEDER | speed, detected |
| | CONVEYOR_001 | 压印输送机 | CONVEYOR | speed, productCount, cycleTime |
| | MOTOR_001 | 压印驱动电机 | MOTOR | temperature, current, speed, power |
| | VISION_001 | 压印质检机 | VISION | passRate, detected |
| | ROBOT_001 | 压印成型单元 | ROBOT | cycleTime, pressure |
| | PACKER_001 | 压印收料机 | PACKER | productCount, cycleTime |
| LINE_002 分拣包装段 | FEEDER_002 | 分拣上料机 | FEEDER | speed, detected |
| | CONVEYOR_002 | 分拣输送机 | CONVEYOR | speed, productCount, cycleTime |
| | MOTOR_002 | 分拣驱动电机 | MOTOR | temperature, current, speed, power |
| | WEIGH_002 | 成品称重机 | WEIGH | weight, passRate |
| | SORTER_002 | 自动分拣机 | SORTER | cycleTime, pressure |
| | PACKER_002 | 分拣包装机 | PACKER | productCount, cycleTime |

前端把两条源产线合并展示为"压印分拣包装一线"（`displayLines`），但 MQTT 主题仍按源产线 `LINE_001`、`LINE_002` 区分。

### 2.2 安全设备（10 类 × 2 条线 = 20 台）

每台设备编号规则为 `{类型}_{产线序号}`，例如 `LIGHT_CURTAIN_001`。

| 类型 | 名称 | 模拟指标 | 接入方式 |
| --- | --- | --- | --- |
| PHOTOELECTRIC | 异物光电传感器 | blocked, responseMs | 数字量 → PLC DI |
| PRESSURE | 皮带压力传感器 | load, threshold | 4–20 mA → 模拟量模块 |
| METAL_DETECTOR | 金属探测器 | metalDetected, sensitivity | 数字量 + RS-485 参数 |
| LIGHT_CURTAIN | 安全光栅 | blocked, responseMs, safetyLevel | 硬接线（Type 4） |
| SMOKE | 烟雾探测器 | smoke, threshold | 4–20 mA / RS-485 |
| HEAT | 消防温感探测器 | temperature, threshold | 4–20 mA / RS-485 |
| GAS | 可燃气体探测器 | lel, threshold | 4–20 mA |
| POWER_MONITOR | 供电质量监测器 | voltage, frequency, upsActive, stateSaved | Modbus RTU（多功能电表） |
| LEAKAGE | 漏电保护器 | leakageCurrent, tripThreshold, rcdTripped | 硬接线 + 辅助触点 |
| SAFETY_PLC | 安全联锁控制器 | interlockActive, mainPower, upsActive 等 | OPC UA / Modbus TCP |

全系统共 32 台设备，默认 1 s 周期，即约 32 条遥测/秒。

### 2.3 三维模型资产与设备映射（2026-10 模型交付）

`models/gltf/factory_line_scene.glb` 是铭牌压印线的压印段场景，可拾取的资产码直接写在
节点 `extras.deviceCode` 上：`FEEDER_001`、`CONVEYOR_001`、`MOTOR_001`、`PRESS_001`、
`VISION_001`、`PLC_001`。

三处资产码与平台设备码并不完全同名，映射统一登记在 `catalog/model-mapping.json`：

| 模型资产码 | 遥测设备码 | 设备类型 | 说明 |
| --- | --- | --- | --- |
| FEEDER_001 | FEEDER_001 | FEEDER | 同名直连 |
| CONVEYOR_001 | CONVEYOR_001 | CONVEYOR | 同名直连 |
| MOTOR_001 | MOTOR_001 | MOTOR | 同名直连 |
| PRESS_001 | ROBOT_001 | ROBOT | 压印机资产沿用 `ROBOT_001` 遥测，由 cycleTime / pressure 驱动压头 |
| VISION_001 | VISION_001 | VISION | 同名直连 |
| PLC_001 | SAFETY_PLC_001 | SAFETY_PLC | 控制柜资产沿用安全联锁设备码 |

模型自带 30 条动画轨道：上料 `suction_head` / `lift_plate` / `carry_001`、电机轴 `shaft`、
压头 `press_head`、质检剔除 `ejector`，以及 24 块物料托板 `product_001_*`。物料轨道没有
`deviceCode`，按 `trackAliases` 归到 `CONVEYOR_001`，由输送机线速度驱动。

前端 `components/modelMotion.ts` 的 `MODEL_DEVICE_ALIASES`、`trackAliases` 与这份配置保持一致，
`tools/check_device_contract.py` 会解析 GLB 的资产码与动画轨道逐项校验，避免模型换版后
页面静默丢设备。

## 3. 协议选型矩阵

| 设备类型 | 现场接口 | 现场协议 | 边缘采集 | 关键点位 | 周期 | 上行 QoS |
| --- | --- | --- | --- | --- | --- | --- |
| MOTOR（变频器驱动） | RS-485 | Modbus RTU，9600/8N1 | pymodbus 轮询 | 运行频率、输出电流、母线电压、故障字、绕组温度 | 1 s | 0 |
| CONVEYOR | RS-485 + DI | Modbus RTU（速度）+ 高速计数（产量） | pymodbus | 线速度、累计计数、节拍 | 1 s | 0 |
| FEEDER | DI/DO + IO-Link | 数字量 + IO-Link（真空压力开关） | IO-Link 主站 → Modbus TCP | 缺料、真空度、取料节拍 | 1 s | 0 |
| VISION | GigE Vision + TCP | 厂商 SDK；结果经 TCP Socket 或 OPC UA 输出 | OPC UA 订阅 / TCP 解析 | OK/NG 计数、通过率、缺陷类型 | 按件事件 | 0 |
| ROBOT | 以太网 | OPC UA（控制器内置 server） | asyncua 订阅 | 节拍、程序号、气压、报警码 | 500 ms | 0 |
| WEIGH | RS-485 / 以太网 | Modbus RTU 或 Modbus TCP | pymodbus | 重量（float32）、判定结果 | 500 ms | 0 |
| SORTER（伺服） | 内部 EtherCAT | 由 PLC 汇总 → Modbus TCP / OPC UA | pymodbus / asyncua | 节拍、气压、分拣计数 | 1 s | 0 |
| PACKER | 以太网 | OPC UA（S7-1200 / 汇川 AM400 等） | asyncua 订阅 | 产量、节拍、状态字 | 1 s | 0 |
| 安全设备（除 SAFETY_PLC） | 硬接线 / 4–20 mA | 不组网（安全回路） | PLC 模拟量/数字量模块 | 触发状态、测量值 | 100 ms 或事件 | 0 |
| SAFETY_PLC | 以太网 | OPC UA 优先，Modbus TCP 兜底 | asyncua 订阅 | 联锁状态、主电源、UPS、复位要求 | 200 ms | 1 |

选择理由：

- **CC-Link / Profinet / EtherCAT 只在设备内部用**。实时性好但需要专用主站卡，跨厂商互通差；
  上位系统只读 PLC 汇总后的结果即可，没有必须直连的理由。
- **OPC UA 优先给 PLC / 机器人 / 视觉**。点位多、语义复杂，OPC UA 的类型系统、订阅机制和
  安全策略比 Modbus 的扁平寄存器更合适。
- **Modbus 给变频器和仪表**。国产变频器与多功能电表默认开放 Modbus-RTU，寄存器表公开，
  实现成本最低。
- **MQTT 只做北向**。现场设备大多不支持 MQTT，且缺少重连与缓存机制，不适合作为设备侧协议。

## 4. 分协议参数

### 4.1 Modbus RTU（现场层）

| 参数 | 取值 |
| --- | --- |
| 物理层 | RS-485 两线屏蔽双绞，终端电阻 120 Ω |
| 波特率 / 格式 | 9600 或 19200，8 数据位，无校验，1 停止位 |
| 从站地址 | 1–32，按设备类型分段（10x 变频器、20x 仪表、30x 传感器） |
| 常用功能码 | 03 读保持寄存器、04 读输入寄存器、01 读线圈、06 写单寄存器、16 写多寄存器 |
| 超时 / 重试 | 300 ms / 2 次 |
| 轮询策略 | 按设备分组串行轮询，单轮周期不超过 1 s |

寄存器地址一律以设备手册为准；本文只约定**点位语义与数据类型**，不固化具体地址。

### 4.2 Modbus TCP（边缘层）

| 参数 | 取值 |
| --- | --- |
| 端口 | 502 |
| 连接方式 | 网关主动连接 IO-Link 主站 / 远程 IO / PLC 的 Modbus 服务端 |
| 单元标识 | 1（单设备）或按站号 |
| 读写 | 周期读 03/04，控制写 06/16 |

### 4.3 OPC UA

| 参数 | 取值 |
| --- | --- |
| 端口 | 4840 |
| 安全策略 | Basic256Sha256 + 用户名密码；调试阶段可 None |
| 订阅 | PublishingInterval 500 ms，采样间隔 250 ms，队列 10 |
| 节点命名 | `ns=2;s={LineCode}.{DeviceCode}.{Point}`，例如 `ns=2;s=LINE_001.MOTOR_001.Current` |
| 会话 | 断线重连，会话超时 60 s |

### 4.4 IO-Link / 模拟量 / 数字量

| 场景 | 方式 |
| --- | --- |
| 真空压力开关 | IO-Link（IODD 参数化），或 PNP 数字量 + 阈值电位器 |
| 料仓料位、缺料检测 | 数字量 DI → PLC |
| 气源压力、压印压力 | 4–20 mA → 模拟量输入模块 |
| 光电、金属探测（异物检测） | 数字量 DI，响应 ≤ 20 ms |

### 4.5 安全回路

- 安全光栅、急停、安全门开关、漏电保护**一律硬接线**进安全 PLC，双通道 + 交叉监测，
  达到 Cat.4 / PL e。
- 网络侧只允许**读**状态（`blocked`、`rcdTripped`、`interlockActive`），不允许经 MQTT 下发停机命令。
- 复位必须现场人工操作；对应模拟器的 `SAFETY_RESET`，且复位后不会自动重启。
- 状态语义与 `docs/architecture.md` 一致：`ALARM`（传感器动作）、`INTERLOCK`（联锁停机）。

## 5. 北向 MQTT 契约（现有实现）

| 项目 | 约定 |
| --- | --- |
| Broker | Mosquitto，`tcp://localhost:1883`（容器内 `mosquitto:1883`） |
| 遥测主题 | `factory/{lineCode}/{deviceCode}/telemetry` |
| 命令主题 | `factory/{lineCode}/{deviceCode}/command` |
| 指令回执 | `factory/{lineCode}/{deviceCode}/command-ack` |
| 心跳 / 遗嘱 | `factory/system/simulator/status`（retain，10 s，QoS 1） |
| 遥测 QoS | 0（1 s 周期，允许丢失） |
| 命令 / 回执 QoS | 1 / 1 |
| 时间戳 | ISO 8601，UTC（`2026-10-04T10:30:00+00:00`） |

遥测报文：

```json
{
  "deviceCode": "MOTOR_001",
  "deviceName": "驱动电机",
  "deviceType": "MOTOR",
  "lineCode": "LINE_001",
  "status": "RUNNING",
  "metrics": {"temperature": 62.5, "current": 5.8, "speed": 1450.0, "power": 3.6},
  "timestamp": "2026-10-04T10:30:00+00:00"
}
```

指令回执报文（每条控制指令都会返回，前端据此提示"已执行"或"被拒绝及原因"）：

```json
{
  "lineCode": "LINE_001",
  "deviceCode": "CONVEYOR_001",
  "command": "START",
  "accepted": false,
  "code": "FAULT_PRESENT",
  "reason": "存在未复位故障：MOTOR_001",
  "mode": "AUTO",
  "timestamp": "2026-10-15T02:00:00+00:00"
}
```

## 6. 点位映射示例

### 6.1 变频器 → MOTOR 指标

| MQTT 指标 | 来源 | 数据类型 | 换算 |
| --- | --- | --- | --- |
| `speed` | 运行频率换算转速 | uint16 | `rpm = freq × 120 / poles` |
| `current` | 输出电流 | uint16 | `× 0.01 A` |
| `temperature` | 绕组 PT100 经温控表 | int16 | `× 0.1 ℃` |
| `power` | 输出功率 | uint16 | `× 0.01 kW`，无此参数时由电压×电流估算 |

### 6.2 称重仪 → WEIGH 指标

| MQTT 指标 | 来源 | 数据类型 | 换算 |
| --- | --- | --- | --- |
| `weight` | 瞬时重量，两个连续寄存器 | float32（大端 ABCD） | 直接取值，单位 kg |
| `passRate` | 上下限判定累计 | uint16 | 由网关按批次统计，不由仪表提供 |

### 6.3 视觉 → VISION 指标

相机本身用 GigE Vision，网关不直接对接相机，只读取视觉软件输出的结果：

| MQTT 指标 | 来源 |
| --- | --- |
| `passRate` | 视觉软件累计 OK/(OK+NG) |
| `detected` | 当前帧是否有工件 |

按件触发，无需 1 s 轮询；若视觉软件只支持 TCP 文本协议，则由适配器解析定长报文。

### 6.4 压印机 → ROBOT_001（模型资产 PRESS_001）

| MQTT 指标 | 来源 | 数据类型 | 换算 |
| --- | --- | --- | --- |
| `cycleTime` | 压印节拍，压机控制器 / PLC | float32 | 秒 |
| `pressure` | 气动压印压力变送器 4–20 mA → PLC | float32 | MPa |

OPC UA 节点按**模型资产码**命名：`ns=2;s=LINE_001.PRESS_001.CycleTime`、
`ns=2;s=LINE_001.PRESS_001.Pressure`。点位配置中 `device_code` 仍是 `ROBOT_001`，
`model_code` 写 `PRESS_001`；网关按配置读点、按设备码上送，前端按别名表驱动 `press_head`。

### 6.5 PLC → SAFETY_PLC_001（模型资产 PLC_001）

| MQTT 指标 | 来源 | 数据类型 |
| --- | --- | --- |
| `interlockActive` | 安全联锁输出状态 | bool |
| `mode` | 运行模式 AUTO / MANUAL / MAINTENANCE | string |
| `mainPower` | 主电源接触器反馈 | bool |
| `safetyEvent` | 当前安全事件码 | string |
| `priority` | 安全优先级 P1–P4 | string |

节点前缀 `ns=2;s=LINE_001.PLC_001.*`。网络侧只读，不允许经 MQTT 下发停机命令（见 4.5）。

### 6.6 安全设备

| 设备 | 上报字段 | 采集方式 |
| --- | --- | --- |
| LIGHT_CURTAIN | `blocked`, `responseMs` | 安全 PLC 的 OPC UA 变量（只读） |
| POWER_MONITOR | `voltage`, `frequency`, `upsActive` | 多功能电表 Modbus RTU（03 功能码） |
| LEAKAGE | `leakageCurrent`, `rcdTripped` | 漏电保护器辅助触点 → DI + 剩余电流变送器 |

## 7. 采样与带宽预算

| 项目 | 数值 |
| --- | --- |
| 工序设备 | 12 台 |
| 安全设备 | 20 台 |
| 遥测频率 | 1 Hz / 台（视觉按件） |
| 消息速率 | 约 32 msg/s |
| 单条报文 | 约 200–300 B |
| 带宽占用 | 约 7–10 KB/s，QoS 0 足够 |
| 数据库写入 | 32 行/s，建议按 1 min 聚合归档，原始数据保留 7 天 |

`SIM_TICK_SECONDS` 可调整周期（0.1–60 s），心跳间隔由 `SIM_HEARTBEAT_SECONDS` 控制（默认 10 s）。

## 8. 与现有代码的对应关系

| 位置 | 现状 |
| --- | --- |
| `catalog/device-catalog.json` | 产线与设备唯一权威定义，模拟器、seed、前端共享 |
| `catalog/model-mapping.json` | 新增：GLB 资产码 ↔ 遥测设备码、动画轨道归属 |
| `catalog/protocol-mapping.json` | 新增 `model_code` 溯源字段，覆盖模型中的 6 台设备 |
| `services/device-simulator/simulator/publisher.py` | 连接重试、遗嘱、指令订阅、发布计数 |
| `services/device-simulator/simulator/payload.py` | 遥测、回执、心跳三类报文的字段契约 |
| `services/protocol-gateway/gateway/adapters.py` | `MqttAdapter` 已实现；`OpcUaAdapter`、`ModbusTcpAdapter` 按配置轮询/订阅 |
| `gateway/config.py` | 解析点位配置，含 `model_code`、`line_code`、`device_name` |
| `gateway/main.py` | 上送前按配置补齐 `lineCode` / `deviceName`，不再用设备码冒充名称 |
| `gateway/models.py` | `NormalizedTelemetry` 含 `source_protocol`，用于标记 MQTT / OPC_UA / MODBUS_TCP |
| `backend/MqttSubscriber` | 订阅 `factory/+/+/telemetry` 与 `factory/+/+/command-ack` |
| `backend/MqttCommandPublisher` | 发布命令，QoS 1 |

注意：模拟器发布遥测用 QoS 0、后端订阅 QoS 1，按 MQTT 规范实际生效为两者较小值，即 QoS 0。
指令方向相反（发布 QoS 1、订阅 QoS 1），回执才会可靠。

## 9. 实物设备与协议对照

`设备数据.docx`（铭牌压印生产线设备照片图册）描述的 1 号 ABS 铭牌浅压印线、2 号吊牌深压凹打孔线，
与模拟设备类型的对应关系：

| 图册编号 | 实物设备 | 对应模拟类型 | 现场协议 |
| --- | --- | --- | --- |
| 01 | 皮带输送机 | CONVEYOR | 变频器 Modbus RTU + 编码器/光电计数 |
| 02 | 驱动减速电机及变频器 | MOTOR | Modbus RTU（MD200 系列支持 RS-485） |
| 03 | 自动上料机（料仓 + 真空吸盘） | FEEDER | 数字量 DI/DO + IO-Link |
| 04 | 真空发生器及吸盘系统 | FEEDER | IO-Link 压力开关，或 PNP 数字量 |
| 05 / 06 | 1 号线、2 号线气动压印机 | **无对应** | 电磁阀 DO + 压力变送器 4–20 mA |
| 07 | 气动冲孔机 | **无对应** | 同上，另加冲孔计数 DI |
| 08 | PLC 控制柜及触摸屏 | SAFETY_PLC / 各设备汇总 | OPC UA（主），Modbus TCP（备） |
| 09 | 气动系统（阀组、气缸、气源处理） | **无对应** | 压力开关 4–20 mA / IO-Link |
| 10 | 传感器与工业视觉检测 | VISION、安全传感器 | GigE Vision（相机内部）+ OPC UA/TCP（结果） |

压印机已有三维资产 `PRESS_001`（2026-10 模型交付），但遥测仍沿用 `ROBOT_001`，点位按
6.4 读取；冲孔机 `PUNCH` 与气动系统 `AIR_SUPPLY` 目前仍没有对应的模拟设备与模型。
若后续为它们独立建模，应在 `catalog/model-mapping.json` 增加条目，并同步
`catalog/device-catalog.json`、`database/seed.sql`、前端、模拟器与
`catalog/protocol-mapping.json` 五处，`tools/check_device_contract.py` 会逐项校验。

## 10. 待补齐项

1. `ModbusTcpAdapter`、`OpcUaAdapter` 仍为占位实现，需要引入 `pymodbus`、`asyncua` 并配置寄存器/节点映射。
2. MQTT 无认证与 TLS：当前 1883 明文匿名，生产环境应改 8883 + 用户名密码或客户端证书。
3. 后端 `cleanSession=true`，设备离线期间 QoS 1 命令仍会丢失；需要持久会话或落库补发。
4. 压印段仍缺冲孔机、气动系统的设备模型；压印机 `PRESS_001` 目前借用 `ROBOT_001` 遥测，
   后续独立建模时再拆分为独立设备码。
5. 视觉、称重按 1 s 周期广播全部指标，真实设备应按事件触发、只上报变化量。
6. 时钟同步：多协议设备时间戳差异会影响时序分析，建议统一 NTP，报文一律 UTC。
