# 字段与映射核对结果（协议解析）

> 对应《第四阶段任务说明书》5. 协议解析——"核对页面所用字段、设备状态和控制指令的含义"。
> 核对基准：仓库当前 master（`9711a28`）。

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
| `deviceName` | 设备名称（见"不一致项 2"） | ⚠️ 见下 |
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

## 六、发现的不一致（2 项）

### 不一致 1：展示线名称（CI 检查失败，需修复）

- `catalog/device-catalog.json` `displayLines[0].name` = **"压印分拣包装一线"**
- 前端 `apps/web/src/stores/factory.ts` `lines[0].name` = **"压印分拣包装产线"**

`tools/check_device_contract.py` 实测 **1/21 项失败**（仅此项）。修复方案二选一（需组长确认以哪边为准）：
- 方案 A：改前端 `factory.ts` 第 15 行 → `压印分拣包装一线`；或
- 方案 B：改 `catalog` 的 `displayLines.name` → `压印分拣包装产线`。

### 不一致 2：设备显示名漂移（CI 检查不覆盖，需关注）

前端 `factory.ts` 的 `deviceDisplayNames` 硬编码了压印线新命名，**覆盖**了 `catalog`/`seed.sql` 的旧命名：

| 设备 | catalog/seed/simulator（旧） | 前端 deviceDisplayNames（新） |
| --- | --- | --- |
| VISION_001 | 视觉检测机 | 压印质检机 |
| ROBOT_001 | 六轴装配机器人 | 压印成型单元 |
| PACKER_001 | 自动封装机 | 压印收料机 |
| FEEDER_001 / CONVEYOR_001 / MOTOR_001 | 自动上料机 / 主输送机 / 驱动电机 | 压印上料机 / 压印输送机 / 压印驱动电机 |

`check_device_contract.py` 只校验设备**类型与顺序**、不校验**名称**，因此该漂移不会被 CI 发现。权威定义（catalog）未随页面命名更新，属于"字段含义"漂移风险。建议：与前端/组长确认最终命名后，同步更新 `catalog/device-catalog.json`、`database/seed.sql` 与模拟器，保持单一权威来源。

## 七、与模型交付相关的映射（当前状态）

`apps/web/src/components/modelMotion.ts` 定义了模型资产码 → 遥测设备码的别名：

| 模型资产码 | 遥测设备码 |
| --- | --- |
| `PRESS_001` | `ROBOT_001` |
| `PLC_001` | `SAFETY_PLC_001` |

即 GLB 模型的压印单元节点用 `PRESS_001`，由 `ROBOT_001` 的遥测驱动；`PLC_001` 对应 `SAFETY_PLC_001`。协议配置目前使用遥测码（ROBOT_001/SAFETY_PLC_001），与别名表兼容。

**模型交付后待办**（按任务书"模型交付后调整设备映射"）：

1. 模型若新增部件/资产码（如冲孔 `PUNCH`、气源 `AIR`），需要：扩展 `MODEL_DEVICE_ALIASES`；同步 `catalog`、`seed`、前端、模拟器、`protocol-mapping.json` 五处。
2. 核对模型 JSON 控制文件的部件/动作名与设备码、状态、指令的对应关系（模型 JSON 控制文件由三维建模交付）。
3. 按真实设备手册替换 `protocol-mapping.json` 的占位寄存器地址/节点 ID，配合联调。

## 八、核对结论

- ✅ 字段名、状态语义、指令集、指标键：六处一致。
- ✅ 协议配置与对接方案同系统字段一致，无需改动。
- ❌ 待修：展示线名称不一致（CI 已失败，建议按方案 A 改前端或方案 B 改 catalog）。
- ⚠️ 待确认：设备显示名新旧命名漂移，需统一权威来源。
- 📌 待办：模型交付后的映射扩展与联调（见第七节）。
