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

**原则**：三维页只消费后端数据，不生成任何状态或数值。后端不可用时明确显示"未连接"，
不会用假数据冒充实时。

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

## 3. 模式

| 模式 | 触发 | 表现 |
|---|---|---|
| 实时数据（绿） | 收到有效快照且未超时 | 状态灯、自动播放/暂停、倍速跟随输送速度、HUD 显示后端值 |
| 演示动画（黄） | 无快照，或手动切换 / `?demo=1` | 保持原模型动画，HUD 隐藏/标注"未连接设备数据" |
| 实时不可用（红） | `?live=1` 但后端不可用，或实时中断 | 明确提示不可用，暂停自动播放，不偷偷降级 |

- 顶栏按钮可随时切换实时 / 演示；
- 实时模式下锁定播放/步进/复位/时间轴，避免与后端状态冲突。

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

## 6. 如何验证数据是真实的（演示前必做）

1. 启动后端 + 模拟器，打开 `/twin`：顶栏应为绿色「实时数据」，HUD 显示"后端 /ws · MQTT 遥测"与最后更新时间；
2. 在产线控制台注入故障：三维对应工位 1 秒内变红并暂停；
3. 停掉模拟器：8 秒后对应设备变灰「遥测超时」；
4. 停掉后端：顶栏变红「实时不可用」，三维暂停；
5. 直接打开 `v43.html`（不经 Vue）：仍是模型动画演示，不显示任何数值。

## 7. 演示与回滚

- 演示当天可用 `?demo=1` 强制纯动画，避免后端异常影响演示；
- 需要展示实时能力时用默认地址，并确认顶栏为绿色；
- 回滚：本功能全部在 `feat/twin-live-state` 分支的 9 个提交内，可整体 revert 或只回滚单个提交；
- 不涉及后端、MQTT、catalog、GLB 的修改，回滚不影响其他模块。
