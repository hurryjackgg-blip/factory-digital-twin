# 第一阶段接口

## 查询设备

`GET /api/devices`

返回设备基础信息。实时指标通过 WebSocket 接收。

## 健康检查

`GET /health`

用于 Docker、答辩演示和部署检查。

## 历史遥测

`GET /api/telemetry/{deviceCode}?limit=50`

返回指定设备最近的遥测记录。

## 告警

- `GET /api/alarms?status=OPEN`：查询告警
- `POST /api/alarms/{id}/resolve`：确认处理告警

## WebSocket

- Endpoint：`ws://localhost:8080/ws`
- STOMP topic：`/topic/telemetry`
- 消息体：`TelemetryMessage`

```json
{
  "deviceCode": "MOTOR_001",
  "deviceType": "MOTOR",
  "status": "RUNNING",
  "metrics": {"temperature": 62.5},
  "timestamp": "2026-10-04T10:30:00Z"
}
```

- STOMP topic：`/topic/command-ack`
- 消息体：`CommandAck`（设备侧对每条控制指令的执行结果，见下）

## 设备控制

`POST /api/devices/{lineCode}/{deviceCode}/command`

请求体：

```json
{ "command": "START" }
```

可选参数 `durationMs`（仅 `JOG` 使用，默认 3000，范围 200–60000）。

支持的完整命令集：

| 分类 | 指令 | 最低角色 |
| --- | --- | --- |
| 整线 | `START`、`STOP` | OPERATOR |
| 模式 | `MODE_AUTO`、`MODE_MANUAL` | OPERATOR |
| 单机 | `JOG` | OPERATOR |
| 整线 | `RESET`、`RESET_ALL` | MAINTAINER |
| 单机 | `INJECT_FAULT`（`FAULT`）、`CLEAR_FAULT`、`OVERHEAT`、`COOL_DOWN` | MAINTAINER |
| 模式 | `MODE_MAINTENANCE` | MAINTAINER |
| 安全 | `FOREIGN_OBJECT`、`HUMAN_INTRUSION`、`FIRE`、`POWER_LOSS`、`VOLTAGE_SAG`、`LEAKAGE`、`SAFETY_RESET` | MAINTAINER |

接口返回 `202 Accepted` 表示"MqttCommandPublisher 已发出"，**不代表设备已执行**。
执行结果通过 `command-ack` 返回：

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

常见拒绝码：`MODE_NOT_ALLOWED`、`INTERLOCK_ACTIVE`、`FAULT_PRESENT`、`MANUAL_ORDER_VIOLATION`、
`RESET_REQUIRED`、`UNKNOWN_DEVICE`、`UNKNOWN_COMMAND`、`NO_SAFETY_EVENT`。

### 最近一次指令回执

`GET /api/devices/{lineCode}/command-ack`

返回该产线最近一次指令回执（内存缓存），页面刷新后也能确认"刚才那条指令到底执行了没有"；
没有任何回执时返回 `404`。

## 模拟器状态

设备模拟器每 10 秒向 MQTT 主题 `factory/system/simulator/status` 发布一条 retain 心跳，
异常断开时由 MQTT 遗嘱发布 `online=false`：

```json
{
  "clientId": "device-simulator-4321",
  "online": true,
  "lineCodes": ["LINE_001", "LINE_002", "LINE_003"],
  "processDeviceCount": 18,
  "safetyDeviceCount": 30,
  "telemetryPerSecond": 48,
  "tickSeconds": 1.0,
  "publishFailures": 0,
  "timestamp": "2026-10-15T02:00:00+00:00"
}
```
