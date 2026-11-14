# 设备清单（唯一权威定义）

`device-catalog.json` 是两条源产线（LINE_001 压印段 + LINE_002 分拣包装段）、12 台工序设备、每线 10 台安全设备的唯一权威定义，模拟器在启动时读取它。前端把两条源线合并展示为一条"压印分拣包装一线"，对应文件里的 `displayLines`。

## 为什么要有这个文件

在这之前，同一份设备清单存在三个副本：

| 副本 | 位置 | 用途 |
| --- | --- | --- |
| `LINE_CONFIGS` | `services/device-simulator/simulator/main.py` | 遥测生成 |
| `device` 表种子 | `database/seed.sql` | 设备台账 |
| `lineEquipmentTypes` | `apps/web/src/stores/factory.ts` | 前端产线/孪生页面过滤 |

三者不一致时不会报错，而是静默失效：例如只在模拟器里加一种新设备，前端 `belongsToConfiguredLine` 会把它过滤掉，产线页和孪生页看不到它，只有设备管理页能看到。

现在以本文件为准，另外两份副本由 `tools/check_device_contract.py` 校验：

```powershell
python tools/check_device_contract.py
```

校验失败会返回退出码 1，`README`、`docs/testing.md` 和 CI 都引用了它。

同目录还有两份配套配置：

| 文件 | 作用 |
| --- | --- |
| `model-mapping.json` | 三维模型资产码（GLB `extras.deviceCode`）↔ 遥测设备码、动画轨道归属。新模型交付后先改这里。 |
| `protocol-mapping.json` | Modbus 寄存器 / OPC UA 节点点位，`model_code` 回溯到模型资产码。接真实设备时按手册填地址。 |

三份文件的一致性也由同一个校验脚本检查：GLB 根节点资产码、动画轨道、设备类型与名称、
点位指标键都会逐项核对。

## 约定

- **设备编号**：`<类型>_<产线编号后三位>`，例如 `LINE_001` 的 `MOTOR` 是 `MOTOR_001`。编号是前端、后端、三维场景和设备模拟器之间的唯一关联键，不要随意修改。
- **`devices` 顺序即工艺顺序**：手动模式下"按上料 → 输送 → 检测 → 装配 → 包装逐段点动"的放行规则依赖这个顺序。
- **安全设备不写入 `seed.sql`**：后端在收到遥测时通过 `ON DUPLICATE KEY UPDATE` 自动登记，因此数据库里只预置 12 台工序设备。
- **`displayLines` 描述前端展示线**：一条展示线可以合并多条源产线（`sourceLines`）。校验脚本会核对它与前端 `stores/factory.ts` 里的 `lines` 是否一致，改线名或合并关系时两边都要改。
- **`safetyEventDevices`** 描述每类安全事件会点亮哪些传感器；后端 `TelemetryService` 的告警描述表与它一一对应，改动事件名时两处都要改。
- **温度模型**：`temperatureModel.baseCelsius + perLineStepCelsius * 产线序号` 是电机温度基线；`OVERHEAT` 指令在此基础上按 `overheatRampSeconds` 爬升到 `overheatRampCelsius`，确保跨过后端 `highTemperatureAlarmCelsius`（75 ℃）阈值。这条链路是可复现的，不再依赖随机数。
