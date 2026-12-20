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

## Windows 本地开发

1. 启动本机 MySQL 服务。首次运行时创建数据库 `digital_twin`，为后台使用的账号授予该库权限。用 MySQL 客户端按顺序导入表结构和种子数据。已有数据库时可直接使用。
2. 用本机 Mosquitto 服务启动 MQTT，确保监听端口 `1883`。也可以用 `mosquitto -c deploy/mosquitto/mosquitto.conf` 从项目根目录加载仓库的配置，供本地演示使用。
3. 按 [项目 README](../README.md) 启动 Spring Boot、Vue 和设备模拟器。若数据库账号与后台默认值不同，在启动后台的终端设置 `MYSQL_USER` 和 `MYSQL_PASSWORD`。主机、端口和库名可通过 `MYSQL_HOST`、`MYSQL_PORT` 和 `MYSQL_DATABASE` 设置。

在 MySQL 客户端中，替换为实际项目路径后导入：

```sql
CREATE DATABASE IF NOT EXISTS digital_twin DEFAULT CHARACTER SET utf8mb4;
USE digital_twin;
SOURCE E:/项目目录/factory-digital-twin/database/schema.sql
SOURCE E:/项目目录/factory-digital-twin/database/seed.sql
```

模型解压所需的 `SEVEN_ZIP_EXECUTABLE` 可指向本机安装的 7-Zip。前端构建产物位于 `apps/web/dist`，包含当前三维页面、v46 网页模型和安全 PLC 页面。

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
