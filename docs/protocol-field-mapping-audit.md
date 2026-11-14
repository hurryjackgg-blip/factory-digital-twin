# 字段与映射核对结果（协议解析）

> 对应《第四阶段任务说明书》5. 协议解析——"核对页面所用字段、设备状态和控制指令的含义"。
> 核对基准：仓库 master（`ab6432b`），2026-11-14 按新交付模型更新。
> 复核命令：`python tools/check_device_contract.py`（当前 139 项全部通过）。

## 一、核对范围与方法

把以下六处拉通对比：

| # | 来源 | 文件 |
| --- | --- | --- |
| 1 | 设备权威定义 | `catalog/device-catalog.json` |
| 2 | 台账种子 | `database/seed.sql` |
| 3 | 设备模拟器（状态机/指标/报文） | `services/device-simulator/simulator/{state,metrics,payload,publisher}.py` |
| 4 | 后端字段模型 | `services/backend/.../model/{Device,TelemetryMessage,DeviceCommand}.java` |
| 5 | 前端字段使用 | `apps/web/src/stores/factory.ts`、`apps/web/src/components/{modelMotion,modelFraming}.ts` |
| 6 | 协议配置与方案 | `catalog/protocol-mapping.json`、`docs/real-device-integration.md` |

方法：读源码逐字段对比，并实际运行 `python tools/check_device_contract.py` 复核。

## 二、核心字段清单（五处一致）

| 字段 | 含义 | 一致？ |
| --- | --- | --- |
| `deviceCode` | 设备唯一标识，规则 `{类型}_{产线序号后3位}`，如 `MOTOR_001` | ✅ |
| `deviceType` | 设备类型，与 `catalog` 的 type 一致（FEEDER/CONVEYOR/MOTOR/VISION/ROBOT/WEIGH/SORTER/PACKER + 10 类安全设备） | ✅ |
| `lineCode` | 源产线 `LINE_001` / `LINE_002`；前端另有展示线 `LINE_001`（合并两条源线） | ✅ |
| `deviceName` | 设备名称（见第六节，已统一到清单） | ✅ |
| `status` | 设备状态（见第三节） | ✅ |
| `metrics` | 指标键值对（见第四节） | ✅ |
| `timestamp` | ISO 8601 UTC 时间戳 | ✅ |
| `sourceProtocol` | 协议来源标记（网关层：MQTT / MODBUS_TCP / OPC_UA） | ✅ |

后端 `TelemetryMessage`（deviceCode/deviceName/deviceType/lineCode/status/metrics/timestamp）与模拟器 MQTT 报文字段一一对应；网关 `NormalizedTelemetry` 在此基础上增加 `sourceProtocol`，上送时补齐 `lineCode`/`deviceName`，后端无需改动。

## 三、设备状态（语义一致）

模拟器状态机定义 5 种状态（`state.py`），前端在其上派生 `OFFLINE`：

| 状态 | 含义 | 来源 |
| --- | --- | --- |
| `RUNNING` | 运行中 | 模拟器 |
| `STOPPED` | 已停止 | 模拟器 |
| `FAULT` | 单机故障 | 模拟器 |
| `INTERLOCK` | 安全联锁停机 | 模拟器（故障优先于联锁） |
| `ALARM` | 安全传感器动作 | 模拟器（仅安全设备） |
| `OFFLINE` | 遥测超时（前端按 8s 无数据派生） | 前端 |

注意：`MAINTENANCE` 是**运行模式**（AUTO/MANUAL/MAINTENANCE）取值，不是设备状态；前端 `statusLabel` 收录了它的中文名（"维护中"），属于无害冗余，设备 `status` 不会出现该值。

## 四、控制指令（语义一致）

模拟器 `state.py` 三类指令，与 README 命令表、前端调用一致：

- 整线：`START`、`STOP`、`RESET`、`RESET_ALL`、`MODE_AUTO`、`MODE_MANUAL`、`MODE_MAINTENANCE`
- 单机：`INJECT_FAULT`（`FAULT` 同义）、`CLEAR_FAULT`、`JOG`、`OVERHEAT`、`COOL_DOWN`
- 安全：`FOREIGN_OBJECT`、`HUMAN_INTRUSION`、`FIRE`、`POWER_LOSS`、`VOLTAGE_SAG`、`LEAKAGE`、`SAFETY_RESET`

约定：前端整线指令把命令下发给每条源产线的 `CONVEYOR_xxx`（作为"整线代理设备"），回执按源产线接收、展示线取最新一条。每类指令的执行/拒绝原因码（`ACCEPTED`、`FAULT_PRESENT`、`INTERLOCK_ACTIVE` 等 10 个）前后端一致。

## 五、指标键（一致）

前端 `metricName` 覆盖模拟器产出的全部指标键（`check_device_contract.py` 已通过该检查）；前端趋势图只取动态数值指标（`dynamicMetricKeys`：speed/productCount/temperature/current/power/cycleTime/passRate/pressure/weight/load/responseMs/smoke/lel/voltage/frequency/leakageCurrent/jogRemainingMs），布尔量与阈值不进趋势图。

协议配置 `catalog/protocol-mapping.json` 所用指标名（speed/current/temperature/power/weight/passRate/voltage/frequency/cycleTime/pressure/detected/interlockActive）与模拟器 `metrics.py` 键名完全一致，✅ 对接配置与系统字段保持了一致。

## 六、已修复的不一致（2026-11-14）

### 6.1 展示线名称（已修复）

`catalog/device-catalog.json` 的 `displayLines[0].name` 与前端 `factory.ts` 的 `lines[0].name`
统一为 **"压印分拣包装一线"**，`tools/check_device_contract.py` 的展示线校验通过。

### 6.2 设备显示名漂移（已修复，并纳入校验）

原先前端 `deviceDisplayNames` 硬编码压印/分拣新命名，覆盖了 `catalog`/`seed.sql` 的旧命名。
本轮以页面实际命名为准，一次性同步：

| 设备 | 旧名称（catalog/seed） | 现名称（三处一致） |
| --- | --- | --- |
| FEEDER_001 / FEEDER_002 | 自动上料机 | 压印上料机 / 分拣上料机 |
| CONVEYOR_001 / CONVEYOR_002 | 主输送机 | 压印输送机 / 分拣输送机 |
| MOTOR_001 / MOTOR_002 | 驱动电机 | 压印驱动电机 / 分拣驱动电机 |
| VISION_001 | 视觉检测机 | 压印质检机 |
| ROBOT_001 | 六轴装配机器人 | 压印成型单元 |
| PACKER_001 / PACKER_002 | 自动封装机 | 压印收料机 / 分拣包装机 |
| WEIGH_002 | 动态称重机 | 成品称重机 |
| SORTER_002 | 伺服分拣机 | 自动分拣机 |

同步范围：`catalog/device-catalog.json`、`database/seed.sql`、前端 `deviceDisplayNames`，
以及 `catalog/protocol-mapping.json` 的 `device_name`。校验脚本新增"前端显示名 = 清单名称"检查，
再出现漂移会直接失败。

## 七、模型资产与协议映射（按新模型更新）

2026-10 交付的 `models/gltf/factory_line_scene.glb` 只包含 LINE_001 压印段的 6 个资产：
`FEEDER_001`、`CONVEYOR_001`、`MOTOR_001`、`PRESS_001`、`VISION_001`、`PLC_001`。
新增 `catalog/model-mapping.json` 作为"模型资产码 ↔ 遥测设备码"的唯一映射：

| 模型资产码 | 遥测设备码 | 类型 | 说明 |
| --- | --- | --- | --- |
| FEEDER_001 | FEEDER_001 | FEEDER | 同名直连 |
| CONVEYOR_001 | CONVEYOR_001 | CONVEYOR | 同名直连 |
| MOTOR_001 | MOTOR_001 | MOTOR | 同名直连 |
| PRESS_001 | ROBOT_001 | ROBOT | 压印机资产借用 ROBOT_001 遥测 |
| VISION_001 | VISION_001 | VISION | 同名直连 |
| PLC_001 | SAFETY_PLC_001 | SAFETY_PLC | 控制柜资产借用安全联锁设备码 |

同时明确动画轨道归属：`suction_head` / `lift_plate` / `carry_001` → FEEDER_001，
`shaft` → MOTOR_001，`press_head` → PRESS_001，`ejector` → VISION_001，
24 条 `product_001_*` 物料轨道按 `trackAliases` 归到 CONVEYOR_001（由线速度驱动）。

相应更新：

1. `catalog/protocol-mapping.json` 升到 version 2：覆盖模型中的 6 台设备，新增
   CONVEYOR_001 / FEEDER_001 点位，压印机节点按模型资产码 `LINE_001.PRESS_001.*` 命名，
   每台设备增加 `model_code` 溯源字段。
2. 网关 `config.py` 解析 `model_code`；`main.py` 上送前按配置补齐 `lineCode` / `deviceName`
   （原实现用设备码冒充名称，已修复）。
3. 前端 `modelMotion.ts` 的 `MODEL_DEVICE_ALIASES` 与 `trackAliases` 与配置保持一致，
   孪生页选中压印机/控制柜时显示对应模型资产码。

## 八、核对结论

- ✅ 字段名、状态语义、指令集、指标键：六处一致。
- ✅ 设备名称、展示线名称已统一，校验脚本覆盖。
- ✅ 协议点位覆盖新模型的全部 6 台设备，`model_code` 可双向溯源。
- ✅ `python tools/check_device_contract.py`：139 项全部通过。
- 📌 待办：`protocol-mapping.json` 的寄存器地址 / OPC UA 节点仍是占位示例，接真实设备前
  需按手册核对；压印机的 `PUNCH`、气动系统尚未建模与配置点位。
