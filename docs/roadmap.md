# 开发路线

## Milestone 1（已完成）

- 单仓库骨架
- MySQL/MQTT Docker 基础设施
- Spring Boot REST、MQTT、WebSocket
- Vue3 设备监控页面
- Python MQTT 设备模拟器

## Milestone 2（已完成）

- Three.js 程序化工业场景和设备状态联动（真实 GLB 替换流程已文档化）
- 告警规则与历史数据接口
- 设备控制命令闭环

## Milestone 3（部分完成）

- OPC UA / Modbus TCP 适配器
- 演示登录（已完成）；Spring Security/JWT、RBAC、审计日志（待增强）
- Docker 化构建和 CI

## 当前交付状态

Milestone 1、Milestone 2 的功能和 Milestone 3 的部署/协议骨架已经落地。剩余增强项主要是：外部高精度 GLB 资产、生产级认证权限、完整 OPC UA/Modbus 实机映射和 CI 平台凭据配置。

## Milestone 4（已完成，2026-10-15）

- 设备模拟器缺陷修复：瞬时点动、手动顺序回卷、可复现的高温告警、整线/单机复位语义分离
- 指令回执闭环：`command-ack` 主题 + 后端 `/topic/command-ack` + 前端提示
- 离线可见：retain 心跳、MQTT 遗嘱、前端遥测超时判定
- 工程化：设备清单唯一化与一致性校验、状态机纯函数化、60+ 单元测试、链路冒烟脚本

详见 `docs/changes-2026-10-15.md`。
