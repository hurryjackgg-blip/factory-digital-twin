// Twin 遥测桥接纯逻辑断言（node scripts/test-twin-bridge.mjs）
import assert from 'node:assert/strict'
import {
  TWIN_BRIDGE_VERSION,
  TWIN_STALE_MS,
  buildTwinSnapshot,
  isValidSnapshot,
  sanitizeMetrics,
  sanitizeName,
  shouldPublish,
  summarizeDevices,
  toDeviceState,
} from '../src/twin/bridge.js'

let checks = 0
const check = (condition, message) => {
  assert.ok(condition, message)
  checks += 1
  console.log('  [OK]', message)
}

console.log('== 字段白名单 ==')
check(
  JSON.stringify(sanitizeMetrics({ speed: 1.6, productCount: 1067, evil: 'x', temperature: Number.NaN })) ===
    JSON.stringify({ speed: 1.6, productCount: 1067 }),
  '只保留白名单字段，丢弃未知字段与非有限数',
)
check(JSON.stringify(sanitizeMetrics(null)) === '{}', '空指标返回空对象')

console.log('== 遥测新鲜度 ==')
const fresh = toDeviceState({ code: 'CONVEYOR_001', status: 'RUNNING', metrics: { speed: 1.2 }, ts: 1000 }, 1000 + TWIN_STALE_MS - 1)
check(fresh.stale === false, '未超过 8 秒不算超时')
const stale = toDeviceState({ code: 'CONVEYOR_001', status: 'RUNNING', metrics: {}, ts: 1000 }, 1000 + TWIN_STALE_MS + 1)
check(stale.stale === true, '超过 8 秒标记 stale')
const noTs = toDeviceState({ code: 'FEEDER_001', status: 'RUNNING', metrics: {} }, 5000)
check(noTs.stale === true, '没有时间戳视为 stale')

console.log('== 快照结构 ==')
const snapshot = buildTwinSnapshot({
  now: 2000,
  connected: true,
  lineStatus: 'RUNNING',
  devices: [
    { code: 'FEEDER_001', status: 'RUNNING', metrics: { productCount: 12 }, ts: 1900 },
    { code: '', status: 'OFFLINE' },
  ],
})
check(snapshot.v === TWIN_BRIDGE_VERSION, '快照带协议版本号')
check(snapshot.devices.length === 1, '丢弃没有设备码的条目')
check(snapshot.devices[0].code === 'FEEDER_001', '保留设备码')
check(snapshot.devices[0].name === 'FEEDER_001', '没有名称时用设备码兜底')
const named = buildTwinSnapshot({ now: 2000, devices: [{ code: 'MOTOR_001', name: '立式铣削中心', status: 'RUNNING', ts: 1900 }] })
check(named.devices[0].name === '立式铣削中心', '携带中文设备名')
check(sanitizeName('x'.repeat(80)).length === 40, '超长名称截断到 40 字')
check(isValidSnapshot(snapshot) === true, '合法快照通过校验')
check(isValidSnapshot({ v: 999, devices: [], connected: true }) === false, '版本不符不通过校验')
check(isValidSnapshot(null) === false, 'null 不通过校验')

console.log('== 限流与变化检测 ==')
const base = buildTwinSnapshot({ now: 1000, connected: true, lineStatus: 'RUNNING', devices: [{ code: 'ROBOT_001', status: 'RUNNING', metrics: { speed: 1 }, ts: 1000 }] })
const sameLater = buildTwinSnapshot({ now: 1050, connected: true, lineStatus: 'RUNNING', devices: [{ code: 'ROBOT_001', status: 'RUNNING', metrics: { speed: 1 }, ts: 1050 }] })
check(shouldPublish(base, sameLater) === false, '无变化且未到最小间隔时不重复发送')
check(shouldPublish(null, base) === true, '首次发送')
const statusChanged = buildTwinSnapshot({ now: 1060, connected: true, lineStatus: 'RUNNING', devices: [{ code: 'ROBOT_001', status: 'FAULT', metrics: { speed: 0 }, ts: 1060 }] })
check(shouldPublish(base, statusChanged) === true, '状态变化立即发送')
const metricChanged = buildTwinSnapshot({ now: 1070, connected: true, lineStatus: 'RUNNING', devices: [{ code: 'ROBOT_001', status: 'RUNNING', metrics: { speed: 2 }, ts: 1070 }] })
check(shouldPublish(base, metricChanged) === true, '指标变化立即发送')
const laterEnough = buildTwinSnapshot({ now: 1400, connected: true, lineStatus: 'RUNNING', devices: [{ code: 'ROBOT_001', status: 'RUNNING', metrics: { speed: 1 }, ts: 1400 }] })
check(shouldPublish(base, laterEnough) === true, '超过最小间隔后兜底发送')

console.log('== 状态汇总 ==')
const summary = summarizeDevices(buildTwinSnapshot({
  now: 10000,
  connected: true,
  lineStatus: 'RUNNING',
  devices: [
    { code: 'A_001', status: 'RUNNING', ts: 9900 },
    { code: 'B_001', status: 'FAULT', ts: 9900 },
    { code: 'C_001', status: 'INTERLOCK', ts: 9900 },
    { code: 'D_001', status: 'OFFLINE', ts: 1000 },
  ],
}))
check(summary.total === 4, '总设备数正确')
check(summary.running === 1 && summary.fault === 1 && summary.interlock === 1 && summary.offline === 1, '各状态计数正确')
check(summary.stale === 1, '超时设备计数正确')

console.log(`\nTwin bridge: ${checks} 项断言全部通过`)
