# 恒智数字工厂 · 数字孪生系统

面向课程设计的单仓库数字孪生项目，已打通完整数据与控制闭环：

```text
Python 设备模拟器 → MQTT Broker → Spring Boot 后端 → REST/WebSocket → Vue3 前端
```

## 最终交付

项目运行和答辩统一使用网页中的 **v46 三维模型**。仓库随附 `models/gltf/factory-v46.7z`，内含最终 GLB、内嵌贴图和 69 条动画。首次启动时运行 `npm run models:prepare`，进入「生产总览」或「三维数字孪生」即可查看。运行和验收只需这一版模型，可编辑的 `v46.blend` 属于后续建模所需的源工程。 [模型文件、解压路径与校验说明](models/README.md)

| 交接内容 | 入口 |
| --- | --- |
| 厂房 DWG、设备 STEP/STP、可编辑的建模基线、工艺说明和校验清单 | [三维建模交接包](models/continuous-factory-handoff/00_交接说明.md) |
| AMR 机器人、货架 STEP 与三视 DXF | [仓储 CAD 图纸](models/continuous-factory-web/warehouse/) |
| 机器图纸与 CAD 源文件：滚筒输送线、数控机床、六轴机械手、立式铣削中心 BT40、机器人抓手 | [机器图纸 models/cad/](models/cad/README.md) |
| 安装照片、模型验收图与替换前后对照 | [三维验收图片](models/preview/README.md) |
| 课程设计验收、系统测试与功能检查 | [验收清单](docs/acceptance-checklist.md) · [测试说明](docs/testing.md) |
| 小组分工、前端交付与协议核对 | [第四阶段任务](docs/stage-4-tasks.md) · [前端交付](docs/frontend-stage4.md) · [协议核对](docs/protocol-field-mapping-review.md) |

## 技术栈

- 前端：Vue 3、TypeScript、Vite、Pinia、Element Plus、Three.js、ECharts
- 后端：Java 17、Spring Boot 3、MyBatis-Plus、MySQL、WebSocket、MQTT
- 设备模拟：Python 3.11、asyncio、Paho MQTT
- 基础设施：Mosquitto、MySQL、Docker Compose

## Windows 本地启动

准备本机 MySQL、Mosquitto、Node.js 20+、Java 17、Maven 3.9+ 和 Python 3.11+。先按 [部署说明](docs/deployment.md) 启动 MySQL 与 Mosquitto，首次运行时导入数据库表结构与种子数据。Maven 本地仓库沿用本机配置。

以下命令分别在三个终端执行。每个终端从项目根目录开始。

```powershell
cd services/backend
mvn spring-boot:run
```

```powershell
cd apps/web
npm ci
npm run models:prepare
npm run dev
```

```powershell
cd services/device-simulator
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m simulator.main
```

前端默认在 [localhost:5173](http://localhost:5173) 启动。端口已占用时，以 Vite 终端输出的地址为准。模型准备命令需要支持 7z 的 bsdtar 或 7-Zip。生产构建 `npm run build` 会自动准备模型。

默认地址：

- 前端：http://localhost:5173
- 后端：http://localhost:8080
- Swagger：http://localhost:8080/swagger-ui.html
- MQTT：localhost:1883
- MySQL：localhost:3306

登录演示账号：

- 用户名：`admin`
- 密码：`admin123`

## 系统页面

- **生产总览**：查看实时产量、设备综合效率（OEE）、合格率、产线状态和生产事件，可进入三维工作台。
- **生产线控制台**：查看工序和设备的联动状态，下发启动、停止、故障和复位命令，查看指令回执。
- **设备实时数据**：查看设备台账、实时参数和历史趋势，支持搜索和筛选。成品出料托盘、空盘升降架、成品搬运机器人和成品仓库旁显示格位、堆叠、搬运进度和库位占用。物流图示根据与三维场景共用的产线仿真时钟计算，设备遥测趋势来自后端。
- **三维数字孪生**：v46 产线跟随系统运行状态，展示工件流转、视觉检测、托盘补料与 AMR 入库。点击「整厂」查看新版门窗、卷帘门和金属屋顶，使用「屋面」切换屋顶及两座建筑交接处的封板。
- **告警中心**：查看设备故障告警和统计，确认待处理告警。
- **安全联锁**：通过系统侧边栏进入，默认打开「实时联锁」。可查看安全 PLC、传感器、供电状态和联锁策略，并触发或复位模拟联锁。「处置演练」页签可独立查看场景触发、保护动作与恢复流程。
- **统计分析**：查看分钟产出折线、质量、设备综合效率和 CSV 导出。

页面统一展示「精密机电连续制造线」。后台保留 `LINE_001` 和 `LINE_002` 协议编号，供 MQTT、设备台账和模拟器使用。三维工序与遥测设备的映射见 [三维联动说明](docs/twin-live-state.md)。

当前登录接口是课程设计演示认证，不是生产级 Spring Security/JWT 权限方案；真实部署应补充密码哈希、用户表、JWT/会话过期、RBAC 和审计日志。

## MQTT 约定

- 遥测：`factory/{lineCode}/{deviceCode}/telemetry`
- 控制：`factory/{lineCode}/{deviceCode}/command`
- 指令回执：`factory/{lineCode}/{deviceCode}/command-ack`
- 模拟器心跳（retain，含离线遗嘱）：`factory/system/simulator/status`

遥测消息示例：

```json
{
  "deviceCode": "MOTOR_001",
  "deviceType": "MOTOR",
  "status": "RUNNING",
  "metrics": {"temperature": 62.5, "current": 5.8, "speed": 1450},
  "timestamp": "2026-10-04T10:30:00Z"
}
```

指令回执示例（每条控制指令都会有一条，前端据此提示"已执行"或"被拒绝及原因"）：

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

## 设备控制命令

| 分类 | 指令 | 说明 |
| --- | --- | --- |
| 整线 | `START` / `STOP` | 自动模式下启动或停止整线 |
| 整线 | `RESET` / `RESET_ALL` | 清除整线全部设备故障，产线保持停止 |
| 单机 | `INJECT_FAULT`（`FAULT`） / `CLEAR_FAULT` | 注入或清除单台设备故障 |
| 单机 | `JOG` | 手动/检修模式限速点动，默认 3 秒后自动结束，可传 `durationMs` |
| 单机 | `OVERHEAT` / `COOL_DOWN` | 复现电机高温告警（8 秒爬升 30 ℃，稳定跨过 75 ℃ 阈值） |
| 模式 | `MODE_AUTO` / `MODE_MANUAL` / `MODE_MAINTENANCE` | 自动 100%、手动 8% 顺序点动、检修 20% 单机点动 |
| 安全 | `FOREIGN_OBJECT`、`HUMAN_INTRUSION`、`FIRE`、`POWER_LOSS`、`VOLTAGE_SAG`、`LEAKAGE` | 触发对应安全联锁事件 |
| 安全 | `SAFETY_RESET` | 人工复位安全联锁，之后需重新启动 |

手动模式只能按"上料 → 输送 → 检测 → 装配 → 包装"的顺序逐段点动，走完一轮后自动回到首道
工序；安全联锁动作期间禁止启动、点动和切换模式。指令与环境变量明细见
`services/device-simulator/README.md`。

## 工作目录索引

| 目录 | 用途和入口 |
| --- | --- |
| `apps/web/` | Vue 前端。路由和业务页面在 `src/router/` 与 `src/views/`，共用组件和样式在 `src/components/` 与 `src/styles/`，前端检查脚本在 `scripts/` |
| `services/backend/` | Spring Boot 后端。提供 REST、WebSocket、MQTT 接入和 MySQL 持久化 |
| `services/device-simulator/`、`services/protocol-gateway/` | Python 设备模拟、控制回执，以及 MQTT、OPC UA、Modbus TCP 协议适配 |
| `catalog/`、`database/` | 设备契约见 [设备清单](catalog/device-catalog.json)，建表和初始化分别见 [schema.sql](database/schema.sql) 与 [seed.sql](database/seed.sql) |
| `models/gltf/`、`models/continuous-factory-web/` | v46 交付压缩包、三维运行场景、厂房装配、仓储动画和安全联锁演练页面。[网页运行资源](models/continuous-factory-web/README.md) |
| `models/continuous-factory-handoff/`、`models/continuous-factory-web/warehouse/` | 厂房 DWG、设备 STEP/STP、建模基线与仓储 STEP/DXF。[建模交接说明](models/continuous-factory-handoff/00_交接说明.md) · [仓储 CAD](models/continuous-factory-web/warehouse/) |
| `models/scripts/`、`models/docs/`、`models/preview/` | 模型导出和校验脚本、建模原始文档与验收图。[三维资产索引](models/README.md) |
| `deploy/`、`docker-compose.yml` | Docker 镜像、Compose、Nginx 与 Mosquitto。[部署说明](docs/deployment.md) |
| `tools/`、`.github/workflows/` | 设备契约校验、链路冒烟与持续集成 |
| `docs/` | [架构与数据流](docs/architecture.md)、[接口](docs/api.md)、[协议](docs/protocols.md)、[测试验收](docs/testing.md)、[设备数据表](docs/设备数据.docx)和[第四阶段任务](docs/stage-4-tasks.md)。按日期归档的变更说明也在此处 |

本地生成的 `models/continuous-factory-web/releases/`、`apps/web/dist/`、依赖缓存和 `artifacts/local-run/` 中的运行记录由 Git 忽略。重新克隆后按启动说明生成运行资源。

## 自检

```powershell
# 设备清单在清单文件、seed.sql、前端之间的三方一致性（CI 中强制执行）
python tools/check_device_contract.py

# 设备模拟器单元测试（不需要 MQTT 与数据库）
python -m pytest services/device-simulator/tests services/protocol-gateway/tests

# 链路冒烟：需要 mosquitto 与模拟器已启动
python tools/smoke_test.py --api http://localhost:8080
```

## 开发约定

```text
feat: 增加设备管理功能
fix: 修复实时数据推送异常
docs: 完善部署文档
```

交付资料入口详见 [架构说明](docs/architecture.md)、[测试与验收](docs/testing.md) 和 [三维资产](models/README.md)。

## 阶段任务说明

- 上阶段工作反馈、第四阶段分工与协作安排见 [第四阶段任务说明书](docs/stage-4-tasks.md)。

## 三维模型与 CAD 资料

- 交付模型（v46 GLB / blend / 导出脚本 / 指纹）：见 [models/README.md](models/README.md)
- 机器图纸与 CAD 源文件（滚筒输送线、数控机床、六轴机械手、立式铣削中心 BT40、机器人抓手）：见 [models/cad/README.md](models/cad/README.md)
- 仓储 CAD（AMR / 货架 STEP、DXF）：见 [models/continuous-factory-web/warehouse/](models/continuous-factory-web/warehouse/)
