# 设备模拟器（device-simulator）

两条源产线（LINE_001 压印段 + LINE_002 分拣包装段，前端合并展示为一条"压印分拣包装一线"）、
12 台工序设备、每线 10 台安全设备的 MQTT 遥测发生器。它是"设备模拟板块"的
主体，负责把产线状态机、指标生成和 MQTT 传输拆开，让业务逻辑可以脱离 broker 测试。

```text
模拟器 ──telemetry──▶ MQTT ──▶ 后端 ──▶ 前端
模拟器 ◀──command──── MQTT ◀── 后端 ◀── 前端
模拟器 ──command-ack─▶ MQTT ──▶ 后端 ──▶ 前端（新增，指令执行结果）
```

## 目录结构

```text
simulator/catalog.py     读取 catalog/device-catalog.json（产线与设备唯一权威定义）
simulator/config.py      环境变量配置
simulator/metrics.py     指标与温度模型（纯函数）
simulator/state.py       产线状态机：指令、模式、点动、安全联锁（纯函数）
simulator/engine.py      每轮遥测生成（纯函数）
simulator/payload.py     MQTT 报文构造（遥测 / 回执 / 心跳）
simulator/publisher.py   MQTT 连接、重试、遗嘱、发布统计
simulator/main.py        编排：装配、主循环、优雅退出
tools/smoke_test.py      链路冒烟检查（验收清单可执行版）
```

## 启动

```powershell
# 基础设施
docker compose up -d mysql mosquitto

cd services/device-simulator
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m simulator.main
```

> **依赖说明**：模拟器必须安装 `paho-mqtt`（`requirements.txt` 已列出）。缺少依赖时会直接报错并提示安装命令，
> **不再使用自带的 MQTT 兜底实现**——那种降级会静默丢失遗嘱（离线状态）、QoS 1 回执和断线重连，
> 直接影响"离线可见"和"指令回执"两个核心能力。

测试与自检：

```powershell
pip install -r requirements-dev.txt
python -m pytest tests
python ..\..\tools\check_device_contract.py   # 校验设备清单在仓库各处是否一致
python ..\..\tools\smoke_test.py              # 需要 mosquitto 与模拟器已启动
```

## 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `MQTT_BROKER_HOST` / `MQTT_BROKER_PORT` | `localhost` / `1883` | broker 地址 |
| `SIM_CLIENT_ID` | `device-simulator-<pid>` | MQTT 客户端编号；留空即带进程号，避免多实例互踢 |
| `SIM_TICK_SECONDS` | `1` | 发布周期，范围 0.1–60 |
| `SIM_SEED` | 未固定 | 随机种子；固定后每次运行数据完全一致，便于演示与回归 |
| `SIM_LINES` | 全部 | 只启用指定源产线，例如 `LINE_002` |
| `SIM_JOG_DURATION_MS` | `3000` | 默认点动时长，范围 200–60000 |
| `SIM_HEARTBEAT_SECONDS` | `10` | 心跳间隔 |
| `SIM_CONNECT_RETRIES` / `SIM_CONNECT_RETRY_DELAY_SECONDS` | `30` / `2` | 启动期连接重试 |
| `SIM_CATALOG_PATH` | 自动查找 | 设备清单路径 |
| `SIM_MAX_TICKS` | `0`（不限） | 只跑固定轮数后退出，用于自动化冒烟 |
| `SIM_STATUS_TOPIC` | `factory/system/simulator/status` | 心跳/遗嘱主题 |

只跑一条产线做演示：

```powershell
$env:SIM_LINES="LINE_001"; $env:SIM_SEED="20261015"; python -m simulator.main
```

## MQTT 主题

| 主题 | 方向 | 说明 |
| --- | --- | --- |
| `factory/{lineCode}/{deviceCode}/telemetry` | 模拟器 → 后端 | 每周期一条，QoS 0 |
| `factory/{lineCode}/{deviceCode}/command` | 后端 → 模拟器 | 控制指令，QoS 1 |
| `factory/{lineCode}/{deviceCode}/command-ack` | 模拟器 → 后端 | 执行结果，QoS 1 |
| `factory/system/simulator/status` | 模拟器 → 运维 | 心跳（retain）+ 离线遗嘱 |

排障时可以直接观察：

```powershell
docker exec -it digital-twin-mosquitto mosquitto_sub -t 'factory/system/simulator/status' -v
docker exec -it digital-twin-mosquitto mosquitto_sub -t 'factory/+/+/command-ack' -v
```

## 指令与回执

每条指令都会返回一条回执，前端据此提示"已执行"或"被拒绝及原因"，不再出现"发出去没有下文"：

```json
{
  "lineCode": "LINE_001",
  "deviceCode": "MOTOR_001",
  "command": "JOG",
  "accepted": false,
  "code": "MANUAL_ORDER_VIOLATION",
  "reason": "手动模式必须按工艺顺序逐段点动，当前允许 FEEDER_001",
  "mode": "MANUAL",
  "timestamp": "2026-10-15T02:00:00+00:00"
}
```

指令分类：

| 分类 | 指令 |
| --- | --- |
| 整线 | `START`、`STOP`、`RESET` / `RESET_ALL`（清全部故障）、`MODE_AUTO`、`MODE_MANUAL`、`MODE_MAINTENANCE` |
| 单机 | `INJECT_FAULT`（`FAULT` 同义）、`CLEAR_FAULT`（只清单台）、`JOG`（可带 `durationMs`）、`OVERHEAT`、`COOL_DOWN` |
| 安全 | `FOREIGN_OBJECT`、`HUMAN_INTRUSION`、`FIRE`、`POWER_LOSS`、`VOLTAGE_SAG`、`LEAKAGE`、`SAFETY_RESET` |

行为约定：

- **点动是瞬时动作**：`JOG` 默认 3 秒后自动结束，避免手动/检修模式下设备一直转下去。
- **手动模式逐段放行**：只能按工艺顺序点动当前工序；走完 6 道工序后自动回到首道工序并累加
  `manualCycleCount`，不会卡死。
- **整线复位与单机复位分开**：`RESET` 清全部故障（不再依赖"目标是不是输送机"这种隐式约定），
  `CLEAR_FAULT` 只清单台。
- **过热可复现**：`OVERHEAT` 后电机温度按 8 秒爬升 30 ℃，稳定跨过后端 75 ℃ 高温告警阈值；
  `COOL_DOWN` 恢复。
- **联锁期间**：设备状态上报 `INTERLOCK`，禁止启动、点动和切换模式，`STOP` 与 `SAFETY_RESET` 仍可用。
