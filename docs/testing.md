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

## 2. 设备清单与协议映射一致性

```powershell
python tools/check_device_contract.py
```

校验四处副本与两类映射：

- `catalog/device-catalog.json`、`database/seed.sql`、`apps/web/src/stores/factory.ts`
  的设备类型、顺序、显示名与指标中文名；
- `catalog/model-mapping.json` 与交付 GLB 的根节点资产码、动画轨道归属；
- `catalog/protocol-mapping.json` 的设备码、名称、模型资产码与点位指标键；
- 前端 `modelMotion.ts` 的别名表与模型映射是否一致。

当前 139 项全部通过，CI 中强制执行。

## 3. 链路冒烟检查

```powershell
docker compose up -d mysql mosquitto
# 另开终端启动后端与模拟器
python tools/smoke_test.py --api http://localhost:8080
```

脚本按顺序验证：遥测链路 → 启动/停止闭环 → 故障注入与复位 → 手动顺序点动（含拒绝原因与
点动自动结束）→ 过热告警跨阈值 → 火灾联锁与人工复位 → 未知指令/未知设备的回执 →
（可选）后端告警接口。退出码为失败项数量。

## 4. 手工联调

1. `docker compose up -d mysql mosquitto`
2. 启动 Spring Boot 后端（`cd services/backend; mvn spring-boot:run`）。
3. 启动设备模拟器（`cd services/device-simulator; python -m simulator.main`）。
4. 访问前端，确认设备卡片每秒更新，产线页面底部"最近指令"区域为空。
5. 点击"停止整线"，确认输送速度变为 0，且控制台出现"最近指令 STOP：已执行"。
6. 选中电机点击"模拟过热"，确认温度在数秒内爬升并跨过 75 ℃，告警中心出现"电机温度过高"。
7. 点击"降温"，确认温度回落。
8. 切换"手动"模式，先点动非首道工序（应被拒绝并给出原因），再按顺序点动，确认每台设备
   约 3 秒后自动停止；走完 6 道工序后回到首道工序。
9. 在安全页点击"模拟火灾"，确认安全 PLC 与工序设备显示"联锁动作"，产线页状态变为
   "联锁动作"，此时"启动整线"被拒绝。
10. 点击"人工复位"后重新启动，确认产线恢复运行。
11. 关掉模拟器进程，确认前端设备在约 8 秒后变为"离线"。
12. 打开设备管理页，检查电机历史遥测表格有数据。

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
npm install
npm run build      # vue-tsc 类型检查 + vite 打包
```

只想做类型检查（更快）：`npx vue-tsc -b`。需要 Node 18+（建议 20 LTS）。
