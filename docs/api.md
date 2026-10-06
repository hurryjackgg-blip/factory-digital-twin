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

## 设备控制

`POST /api/devices/{lineCode}/{deviceCode}/command`

请求体：

```json
{ "command": "START" }
```

支持命令：`START`、`STOP`、`FAULT`、`RESET`。
