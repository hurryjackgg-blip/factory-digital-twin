# 部署说明

## 一键启动基础设施和服务

在项目根目录执行：

```powershell
docker compose up -d --build
```

访问：

- Web：`http://localhost`
- 后端 Swagger：`http://localhost:8080/swagger-ui.html`
- MQTT：`localhost:1883`

## 本地开发

开发时可以只启动 MySQL 和 Mosquitto：

```powershell
docker compose up -d mysql mosquitto
```

然后分别运行 Spring Boot、Vue3 和 Python 设备模拟器。项目不会修改本机 Maven、npm 或 Python 的全局缓存位置。

## 设备模拟器容器

`device-simulator` 服务已经做了三项加固，避免演示时"静默死亡"：

- `depends_on` 使用 `condition: service_healthy`，等 Mosquitto 健康后再启动；
- `restart: unless-stopped`，容器异常退出会自动拉起；
- 启动期带重试（`SIM_CONNECT_RETRIES`，默认 30 次 × 2 秒）。

设备清单通过 `SIM_CATALOG_PATH=/app/catalog/device-catalog.json` 注入，镜像里一并复制了
`catalog/` 目录。常用可调参数（见 `services/device-simulator/README.md`）：

```yaml
environment:
  SIM_LINES: "LINE_001,LINE_002"   # 只演示部分产线
  SIM_SEED: "20261015"             # 固定随机种子，演示数据可复现
  SIM_TICK_SECONDS: "1"
  SIM_HEARTBEAT_SECONDS: "10"
```

## 运行状态检查

```powershell
# 模拟器是否在线（retain 心跳，异常退出时由遗嘱发布 online=false）
docker exec -it digital-twin-mosquitto mosquitto_sub -h localhost -t 'factory/system/simulator/status' -C 1 -v

# 指令回执是否正常
docker exec -it digital-twin-mosquitto mosquitto_sub -h localhost -t 'factory/+/+/command-ack' -v

# 设备清单一致性
python tools/check_device_contract.py
```
