# 工厂传送带流水线数字孪生系统

面向课程设计的单仓库数字孪生项目，已打通完整数据与控制闭环：

```text
Python 设备模拟器 → MQTT Broker → Spring Boot 后端 → REST/WebSocket → Vue3 前端
```

## 技术栈

- 前端：Vue 3、TypeScript、Vite、Pinia、Element Plus、Three.js、ECharts
- 后端：Java 17、Spring Boot 3、MyBatis-Plus、MySQL、WebSocket、MQTT
- 设备模拟：Python 3.11、asyncio、Paho MQTT
- 基础设施：Mosquitto、MySQL、Docker Compose

## 快速启动

要求：Docker Desktop、Node.js 20+、Java 17+、Maven 3.9+、Python 3.11+。

```powershell
docker compose up -d mysql mosquitto

# 后端
cd services/backend
mvn spring-boot:run

# 前端
cd apps/web
npm install
npm run models:prepare   # 首次拉取或更新模型后执行，需要 Blender 5.2
npm run dev

# 模拟器（新终端）
cd services/device-simulator
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m simulator.main
```

完整容器化启动：

```powershell
docker compose up -d --build
```

容器化启动后访问 `http://localhost`；本地开发前端默认访问 `http://localhost:5173`。若端口已占用，Vite 会自动选择下一个端口，本机当前运行地址为 `http://localhost:5174`。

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

- 生产总览：实时产量、OEE、合格率、产线状态和生产事件。
- 生产线监控：查看设备工序联动，下发启动、停止、故障和复位命令。
- 设备管理：设备台账、实时状态、参数、搜索和筛选。
- 三维数字孪生：工业设备场景、动态物料、设备拾取和实时状态映射。
- 告警中心：设备故障自动告警、统计和确认处理。
- 统计分析：产量、质量、OEE、产线绩效图表和 CSV 导出。

系统包含两条源产线（LINE_001 压印段 + LINE_002 分拣包装段，前端合并展示为一条"压印分拣包装一线"）、12 台当前联网模拟设备（另有每线 10 台安全设备）。前端控制页支持启动、停止、模拟故障和复位操作；后端通过 MQTT 发布命令，模拟器执行后再用遥测反馈最新状态并触发告警规则。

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

## 当前目录

```text
apps/web                 Vue3 + Three.js 前端
services/backend         Spring Boot + MyBatis 后端
services/device-simulator Python 设备模拟器
services/protocol-gateway MQTT/OPC UA/Modbus TCP 协议适配层
catalog                  产线与设备清单（模拟器、后端、前端共享的唯一权威定义）
database                 MySQL 表结构和种子数据
models                   三维模型资源约定
deploy                   Dockerfile、Nginx、Mosquitto 配置
tools                    设备清单一致性校验与链路冒烟脚本
docs                     架构、接口、部署和验收文档
```

## 自检

```powershell
# 设备清单在清单文件、seed.sql、前端之间的三方一致性（CI 中强制执行）
python tools/check_device_contract.py

# 设备模拟器单元测试（不需要 MQTT 与数据库）
python -m pytest services/device-simulator/tests

# 链路冒烟：需要 mosquitto 与模拟器已启动
python tools/smoke_test.py --api http://localhost:8080
```

## 开发约定

```text
feat: 增加设备管理功能
fix: 修复实时数据推送异常
docs: 完善部署文档
```

详细设计见 `docs/`。

## 阶段任务说明

- [第四阶段任务说明书](docs/stage-4-tasks.md)：上阶段工作反馈、第四阶段分工与协作安排。第一至第三阶段任务说明后续补充。
