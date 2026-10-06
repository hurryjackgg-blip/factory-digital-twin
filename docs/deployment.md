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
