# 测试和验收

## Python 单元测试

```powershell
python -m pytest services/device-simulator/tests services/protocol-gateway/tests
```

测试覆盖设备遥测 JSON 契约和协议网关统一数据模型。

## 手工联调

1. `docker compose up -d mysql mosquitto`
2. 启动 Spring Boot 后端。
3. 启动设备模拟器。
4. 访问前端，确认设备卡片每秒更新。
5. 点击“停止”，确认传送带速度变为 0。
6. 点击“模拟故障”，确认设备状态为 `FAULT` 并出现告警。
7. 点击“复位”，确认设备回到运行状态。
8. 检查电机历史遥测表格。
