// 三维侧实时状态推导断言（node scripts/test-twin-state.mjs）
import assert from 'node:assert/strict'
import {
  TELEMETRY_GROUPS,
  TWIN_STALE_MS,
  animationSpeedFactor,
  deviceStates,
  groupStates,
  hudRows,
  isLineRunning,
  isModeledTelemetry,
  isSnapshotStale,
  productionClock,
  resolveTwinMode,
  statusColor,
  statusLabel,
} from '../../../models/continuous-factory-web/twin-state.mjs'

let checks = 0
const check = (condition, message) => {
  assert.ok(condition, message)
  checks += 1
  console.log('  [OK]', message)
}
const now = 100000
const snapshot = (overrides = {}) => ({
  v: 1,
  ts: now,
  connected: true,
  lineStatus: 'RUNNING',
  devices: [
    { code: 'FEEDER_001', status: 'RUNNING', metrics: { productCount: 1067 }, ts: now, stale: false },
    { code: 'CONVEYOR_001', status: 'RUNNING', metrics: { speed: 1.6 }, ts: now, stale: false },
    { code: 'MOTOR_001', status: 'RUNNING', metrics: { temperature: 54.5 }, ts: now, stale: false },
    { code: 'ROBOT_001', status: 'RUNNING', metrics: {}, ts: now, stale: false },
    { code: 'VISION_001', status: 'RUNNING', metrics: { passRate: 99.4 }, ts: now, stale: false },
  ],
  ...overrides,
})

console.log('== 模式判定 ==')
check(resolveTwinMode(null, now) === 'demo', '没有快照时是演示模式')
check(resolveTwinMode(snapshot(), now, 'demo') === 'demo', '强制演示优先')
check(resolveTwinMode(snapshot(), now) === 'live', '有效快照是实时模式')
check(resolveTwinMode(snapshot({ connected: false }), now) === 'offline', '断连时是离线模式')
check(resolveTwinMode(snapshot({ ts: now - TWIN_STALE_MS - 1 }), now) === 'offline', '快照超时是离线模式')
check(isSnapshotStale(snapshot(), now) === false, '新鲜快照不算失效')

console.log('== 线体运行判定 ==')
check(isLineRunning(snapshot(), now) === true, 'RUNNING + 有效快照 = 运行')
check(isLineRunning(snapshot({ lineStatus: 'STOPPED' }), now) === false, 'STOPPED 不运行')
check(isLineRunning(snapshot({ connected: false }), now) === false, '断连时不算运行')

console.log('== 三维生产时钟 ==')
const production = snapshot()
const conveyor = production.devices.find(device => device.code === 'CONVEYOR_001')
conveyor.metrics.runSeconds = 79
check(productionClock(production, now + 500)?.seconds === 79.5, '运行时间跨过一轮模型节拍继续累加')
conveyor.status = 'STOPPED'
check(productionClock(production, now + 500)?.seconds === 79, '停机时使用设备上报的停机时刻')
check(productionClock(production, now + 500)?.running === false, '单台输送线停机不会被汇总运行状态覆盖')
conveyor.status = 'RUNNING'
conveyor.metrics.mode = 'MANUAL'
check(productionClock(production, now + 500)?.running === false, '手动点动不会推动整线工序')
check(productionClock(production, now + TWIN_STALE_MS + 1) === null, '遥测超时停止外推')

console.log('== 工位状态映射 ==')
const states = groupStates(snapshot(), TELEMETRY_GROUPS)
check(Object.keys(states).length === 4, '四个工位都有状态')
check(states.feeder.name === '上料工位', '工位显示中文名')
check(states.feeder.deviceName === 'FEEDER_001', '设备名为空时用设备码兜底')
const namedStates = groupStates(snapshot({ devices: snapshot().devices.map(d => ({ ...d, name: '托盘阵列上料机' })) }), TELEMETRY_GROUPS)
check(namedStates.feeder.deviceName === '托盘阵列上料机', '工位状态携带设备中文名')
check(states.feeder.code === 'ROBOT_001' || states.feeder.code === 'FEEDER_001', '上料工位取 FEEDER/ROBOT 之一')
check(states.feeder.status === 'RUNNING', '上料工位运行')
check(states.conveyor.label === '运行中', '输送工位文案正确')
const faulted = snapshot()
faulted.devices = faulted.devices.map(device => device.code === 'ROBOT_001' ? { ...device, status: 'FAULT' } : device)
const faultStates = groupStates(faulted, TELEMETRY_GROUPS)
check(faultStates.feeder.status === 'FAULT', '多设备共用工位时优先显示故障')
check(faultStates.machining.status === 'FAULT', '故障码影响的工位都变红')
check(statusColor('FAULT') === '#e04b52', '故障颜色固定')
check(statusColor('RUNNING', true) === '#68777e', '超时的运行设备显示灰色')
check(statusLabel('INTERLOCK') === '联锁动作', '联锁文案正确')
const staleStates = groupStates(snapshot({ devices: snapshot().devices.map(d => ({ ...d, stale: true })) }), TELEMETRY_GROUPS)
check(staleStates.feeder.label === '遥测超时', '超时设备文案为遥测超时')

console.log('== 动画倍速 ==')
check(animationSpeedFactor(null, 1.6, now) === 0, '无数据不动')
check(animationSpeedFactor(snapshot(), 1.6, now) === 1, '速度 1.6 m/s 对应 1 倍速')
const fast = snapshot()
fast.devices = fast.devices.map(d => d.code === 'CONVEYOR_001' ? { ...d, metrics: { speed: 3.2 } } : d)
check(animationSpeedFactor(fast, 1.6, now) === 2, '速度翻倍 → 2 倍速')
const tooFast = snapshot()
tooFast.devices = tooFast.devices.map(d => d.code === 'CONVEYOR_001' ? { ...d, metrics: { speed: 99 } } : d)
check(animationSpeedFactor(tooFast, 1.6, now) === 3, '异常高速被封顶到 3 倍')
check(animationSpeedFactor(snapshot({ lineStatus: 'STOPPED' }), 1.6, now) === 0, '停机时倍速为 0')

console.log('== HUD 行数据 ==')
const rows = hudRows(snapshot())
check(rows.length === 5, 'HUD 覆盖所有设备')
const feederRow = rows.find(row => row.code === 'FEEDER_001')
check(feederRow.productCount === 1067, '产量取后端值')
check(feederRow.name === 'FEEDER_001', 'HUD 行携带名称（无名称时用码）')
check(feederRow.temperature === null, '缺失指标为 null')
check(feederRow.modeled === true, '有三维实体的设备标记 modeled')
check(isModeledTelemetry('CONVEYOR_001') === true, '输送线有三维实体')
check(isModeledTelemetry('PACKER_001') === false, '下料单元无三维实体')
const perDevice = deviceStates(snapshot())
check(perDevice.CONVEYOR_001.color === '#32c78a', '逐设备状态取运行颜色')
check(perDevice.CONVEYOR_001.label === '运行中', '逐设备状态文案正确')
check(perDevice.FEEDER_001.name === 'FEEDER_001', '逐设备状态名称兜底为设备码')
const staleDevice = deviceStates(snapshot({ devices: snapshot().devices.map(d => d.code === 'ROBOT_001' ? { ...d, stale: true } : d) }))
check(staleDevice.ROBOT_001.color === '#68777e' && staleDevice.ROBOT_001.label === '遥测超时', '超时设备状态灰化')
const withUnmodeled = hudRows(snapshot({
  devices: [...snapshot().devices, { code: 'PACKER_001', status: 'RUNNING', metrics: {}, ts: now, stale: false }],
}))
check(withUnmodeled.find(row => row.code === 'PACKER_001').modeled === false, '未建模设备在 HUD 中标记为无实体')
check(hudRows(null).length === 0, '无快照时没有行')

console.log(`\nTwin state: ${checks} 项断言全部通过`)
