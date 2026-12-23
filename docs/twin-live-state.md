# 三维大屏实时数据联动（Twin Live State）

## 1. 数据链路

```
设备 / 模拟器（services/device-simulator）
  或 协议网关（services/protocol-gateway，Modbus TCP / OPC UA）
        │ MQTT  factory/{line}/{device}/telemetry
        ▼
后端（services/backend）  /api/devices、STOMP /ws /topic/telemetry
        ▼
Vue store（apps/web/src/stores/factory.ts）
        ▼  postMessage（同源、限流 4 次/秒、字段白名单）
三维大屏（models/continuous-factory-web/v43.html + v43.js）
```

设备状态、遥测和控制回执来自后端。三维工序、托盘和货位是根据产线时钟驱动的仿真状态。设备实时数据页和三维场景共用 `warehouse-motion.js` 计算物流进度，页面会标记为产线仿真。后端断连或遥测超时时，实时场景停止推进。

## 2. 消息协议（postMessage）

父 → 子：`{ type: 'twin-snapshot', payload: TwinSnapshot }`

```ts
type TwinSnapshot = {
  v: 1
  ts: number
  connected: boolean
  lineStatus: string
  devices: { code, status, metrics, ts, stale }[]
}
```

子 → 父：`continuous-twin-ready`（模型加载完成）、`twin-request`（请求补发快照）、
`twin-ack`（收到快照）。

字段白名单：`speed / productCount / temperature / current / power / passRate / pressure /
cycleTime / weight / interlockActive / safetyEvent / mainPower`。

## 3. 三维运行模式

| 模式 | 触发 | 表现 |
|---|---|---|
| 实时数据 | 系统内打开 `/twin`，快照有效 | 进度随设备运行、停机和速度变化。整线运行跨过一个工件节拍后继续推进 |
| 本地演示 | 通过 `/twin?demo=1` 进入扫描等演示，或单独访问场景 | 可运行、暂停或拨动时间轴，独立展示模型 |
| 实时不可用 | 系统内等待快照，或快照断连、超时 | 显示等待数据或实时不可用，停止实时进度并禁用整线控制 |

实时模式下，三维页的「启动整线」与「停止整线」通过 Vue 工作台发往后端，并根据产线状态与指令回执更新。步进、复位和时间轴拖动只在本地演示中可用。

## 4. 降级规则

| 情况 | 表现 |
|---|---|
| 遥测超过 8 秒没有更新 | 该设备标"遥测超时"、状态灯变灰 |
| 后端断连 | 模式变"实时不可用"，三维暂停，顶部红色提示 |
| 设备无三维实体（PACKER_001 等） | HUD 标"无三维实体"，不画状态灯 |
| 快照字段非法 / 版本不符 | 忽略并 `console.warn`，不影响渲染 |

## 5. 代码位置

| 文件 | 作用 |
|---|---|
| `apps/web/src/twin/bridge.js` | 快照构建、白名单、stale、限流、汇总（纯逻辑） |
| `apps/web/src/composables/useTwinBridge.ts` | 把 store 数据推给 iframe，处理握手与清理 |
| `models/continuous-factory-web/twin-state.mjs` | 三维侧状态推导（颜色/文案/工位优先级/倍速/HUD 行） |
| `models/continuous-factory-web/v43.js` | 接收快照、状态牌、动画控制、HUD、模式切换 |
| `apps/web/scripts/test-twin-bridge.mjs` | 字段、快照、限流及连接状态 |
| `apps/web/scripts/test-twin-state.mjs` | 生产时钟、遥测状态、动画与设备映射 |

## 6. 联动验收

1. 启动后端和设备模拟器，打开 `/twin`，确认状态为「实时数据」。启动整线，观察三维进度跨过一个工件节拍并继续运行。
2. 在三维页停止整线，确认生产线控制台同步停机，三维进度停在当前工序。重新启动后继续推进。
3. 在生产线控制台注入故障，确认三维对应工位显示故障状态。停掉模拟器或后端，检查遥测超时或断连提示。
4. 在设备实时数据选择成品搬运机器人，检查搬运阶段与三维场景一致。选择有遥测的设备，检查历史趋势。
5. 打开 `/twin?demo=1` 查看视觉扫描演示，确认能操作演示时间轴。
