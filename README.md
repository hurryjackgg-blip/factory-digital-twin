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

- 生产总览：实时产量、OEE、合格率、三条产线状态和生产事件。
- 生产线监控：查看设备工序联动，下发启动、停止、故障和复位命令。
- 设备管理：设备台账、实时状态、参数、搜索和筛选。
- 三维数字孪生：工业设备场景、动态物料、设备拾取和实时状态映射。
- 告警中心：设备故障自动告警、统计和确认处理。
- 统计分析：产量、质量、OEE、产线绩效图表和 CSV 导出。

系统包含三条生产线、18 台当前联网模拟设备。前端控制页支持启动、停止、模拟故障和复位操作；后端通过 MQTT 发布命令，模拟器执行后再用遥测反馈最新状态并触发告警规则。

当前登录接口是课程设计演示认证，不是生产级 Spring Security/JWT 权限方案；真实部署应补充密码哈希、用户表、JWT/会话过期、RBAC 和审计日志。

## MQTT 约定

- 遥测：`factory/{lineCode}/{deviceCode}/telemetry`
- 控制：`factory/{lineCode}/{deviceCode}/command`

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

## 当前目录

```text
apps/web                 Vue3 + Three.js 前端
services/backend         Spring Boot + MyBatis 后端
services/device-simulator Python 设备模拟器
services/protocol-gateway MQTT/OPC UA/Modbus TCP 协议适配层
database                 MySQL 表结构和种子数据
models                   三维模型资源约定
deploy                   Dockerfile、Nginx、Mosquitto 配置
docs                     架构、接口、部署和验收文档
```

## 开发约定

```text
feat: 增加设备管理功能
fix: 修复实时数据推送异常
docs: 完善部署文档
```

详细设计见 `docs/`。
