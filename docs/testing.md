# 测试和验收

## 1. 自动化测试（不需要 MQTT 和数据库）

```powershell
pip install -r services/device-simulator/requirements-dev.txt
python -m pytest services/device-simulator/tests services/protocol-gateway/tests
```

设备模拟器的测试全部驱动纯函数，覆盖：

| 文件 | 覆盖内容 |
| --- | --- |
| `test_catalog.py` | 设备清单结构、编号规则、工艺顺序、温度模型、异常处理 |
| `test_config.py` | 环境变量默认值、覆盖、非法值回落与区间钳制 |
| `test_payload.py` | 遥测/回执/心跳报文字段契约 |
| `test_metrics.py` | 指标键顺序（保护前端"关键参数"）、PLC 字段契约、温度模型 |
| `test_state_machine.py` | 启动停止、故障注入与整线/单机复位、模式切换、手动顺序放行、瞬时点动、安全联锁、过热 |
| `test_engine.py` | 主题格式、状态映射、产量累加、联锁状态、点动剩余时间、过热跨阈值、可复现性 |
| `test_runtime.py` | 主循环装配、回执发布、离线状态、连接失败退出码 |

其中两个是**契约测试**：指标第一个键不能变、`SAFETY_PLC` 必须包含前端读取的字段。
修改模拟器指标时如果破坏前端展示，测试会直接失败。

## 2. 设备清单一致性

```powershell
python tools/check_device_contract.py
```

校验 `catalog/device-catalog.json`、`database/seed.sql`、`apps/web/src/stores/factory.ts`
三处副本，以及模拟器产出的每个指标键是否都有前端中文名。CI 中强制执行。

前端检查在 `apps/web` 执行：

```powershell
npm run test:data
npm run test:charts
npm run test:models
npm run build
```

## 3. 链路冒烟检查

先按 [本地部署说明](deployment.md) 启动 MySQL、Mosquitto、后端和模拟器。

```powershell
python tools/smoke_test.py --api http://localhost:8080
```

脚本按顺序验证：遥测链路 → 启动/停止闭环 → 故障注入与复位 → 手动顺序点动（含拒绝原因与
点动自动结束）→ 过热告警跨阈值 → 火灾联锁与人工复位 → 未知指令/未知设备的回执 →
（可选）后端告警接口。退出码为失败项数量。

## 4. 手工联调

1. 启动本机 MySQL 和 Mosquitto。
2. 启动 Spring Boot 后端（`cd services/backend; mvn spring-boot:run`）。
3. 启动设备模拟器（`cd services/device-simulator; python -m simulator.main`）。
4. 访问前端，确认设备卡片每秒更新，产线页面底部"最近指令"区域为空。
5. 点击"停止整线"，确认输送速度变为 0，且控制台出现"最近指令 STOP：已执行"。
6. 选中电机点击"模拟过热"，确认温度在数秒内爬升并跨过 75 ℃，告警中心出现"电机温度过高"。
7. 点击"降温"，确认温度回落。
8. 切换"手动"模式，先点动非首道工序（应被拒绝并给出原因），再按顺序点动，确认每台设备
   约 3 秒后自动停止；走完 6 道工序后回到首道工序。
9. 从系统侧边栏打开「安全联锁」，在「实时联锁」页签点击「模拟火灾」。确认安全 PLC 和工序设备进入联锁，产线控制台拒绝启动指令。
10. 在「实时联锁」点击「人工复位」，再回到生产线控制台重新启动，确认产线恢复运行。
11. 切换到「处置演练」，观察预设场景的触发条件、保护动作和恢复顺序。切换时两个页签按钮应保持等宽，演练操作不应改变产线控制台的状态。
12. 打开设备实时数据，检查电机的历史遥测和趋势图。依次选择成品出料托盘、空盘升降架、成品搬运机器人和成品仓库，对照三维视图检查 9 个托盘槽位、5 层备盘、AMR 搬运阶段与 32 个仓库库位。
13. 打开三维工作台，点击「整厂」。检查卷帘门、门窗、屋面和车间与仓库前后交接处，再关闭「屋面」确认封板随屋顶隐藏。切回产线，确认视觉检测与工件流转仍可查看。
14. 关闭模拟器，确认前端设备显示离线。

## 5. 后端编译检查

```powershell
cd services/backend
mvn -q compile
```

要求 JDK 17+。注意 `pom.xml` 里**不要**写 `<proc>full</proc>`：该取值只有 JDK 21+ 支持，
在 JDK 17 上会报 `无效的标记: -proc:full`。配置了 `annotationProcessorPaths` 后，
JDK 17 与 21 都能正常触发 Lombok 注解处理。

用 IntelliJ IDEA 自带的 Maven 也可以（无需单独安装 Maven）：

```powershell
$env:JAVA_HOME='D:\JAVA'
& 'D:\IntelliJ IDEA 2025.3.3\plugins\maven\lib\maven3\bin\mvn.cmd' -f services/backend/pom.xml compile
```

## 6. 前端构建检查

```powershell
cd apps/web
npm ci
npm run build      # vue-tsc 类型检查 + vite 打包
```

只想做类型检查（更快）：`npx vue-tsc -b`。需要 Node.js 20 或以上。
