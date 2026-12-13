/**
 * Twin 遥测桥接（纯逻辑，无 DOM / 无 Vue 依赖，可在 node 里跑测试）。
 *
 * 职责：把 store 里的设备与遥测压成一份小快照，交给 iframe 里的三维页。
 * 约束：
 *   - 只保留白名单字段，避免把整包遥测塞进 postMessage；
 *   - 限流（默认 4 次/秒），无变化时按最小间隔兜底；
 *   - 标记 stale（超过 8 秒没有新遥测），三维侧据此显示"遥测超时"。
 */
export const TWIN_BRIDGE_VERSION = 1
export const TWIN_STALE_MS = 8000
export const TWIN_MAX_HZ = 4
export const TWIN_NAME_MAX = 40

export const TWIN_METRIC_KEYS = [
  'speed', 'productCount', 'temperature', 'current', 'power', 'passRate',
  'pressure', 'cycleTime', 'weight', 'interlockActive', 'safetyEvent', 'mainPower', 'mode', 'runSeconds',
]

export const TWIN_STATUS_LABELS = {
  RUNNING: '运行中',
  STOPPED: '已停止',
  FAULT: '故障',
  ALARM: '异常报警',
  INTERLOCK: '联锁动作',
  MAINTENANCE: '维护中',
  OFFLINE: '离线',
}

export function sanitizeMetrics(metrics) {
  const out = {}
  if (!metrics || typeof metrics !== 'object') return out
  for (const key of TWIN_METRIC_KEYS) {
    const value = metrics[key]
    if (typeof value === 'number' && Number.isFinite(value)) out[key] = value
    else if (typeof value === 'boolean') out[key] = value
    else if (typeof value === 'string' && value.length <= 64) out[key] = value
  }
  return out
}

export function sanitizeName(value, fallback = '') {
  const text = String(value || '').replace(/\s+/g, ' ').trim()
  if (!text) return String(fallback || '')
  return text.slice(0, TWIN_NAME_MAX)
}

export function toDeviceState(device, now = Date.now()) {
  const ts = Number(device?.ts) || 0
  const code = String(device?.code || '')
  return {
    code,
    name: sanitizeName(device?.name, code),
    status: String(device?.status || 'OFFLINE'),
    metrics: sanitizeMetrics(device?.metrics),
    ts,
    stale: !ts || now - ts > TWIN_STALE_MS,
  }
}

export function buildTwinSnapshot({ devices = [], connected = false, lineStatus = 'OFFLINE', now = Date.now() } = {}) {
  return {
    v: TWIN_BRIDGE_VERSION,
    ts: now,
    connected: Boolean(connected),
    lineStatus: String(lineStatus || 'OFFLINE'),
    devices: devices.map(device => toDeviceState(device, now)).filter(device => device.code),
  }
}

export function isValidSnapshot(payload) {
  return Boolean(payload)
    && typeof payload === 'object'
    && payload.v === TWIN_BRIDGE_VERSION
    && Array.isArray(payload.devices)
    && typeof payload.connected === 'boolean'
}

export function shouldPublish(previous, next, minIntervalMs = 1000 / TWIN_MAX_HZ) {
  if (!previous || !next) return true
  if (previous.connected !== next.connected) return true
  if (previous.lineStatus !== next.lineStatus) return true
  if (previous.devices.length !== next.devices.length) return true
  for (let index = 0; index < next.devices.length; index += 1) {
    const before = previous.devices[index]
    const after = next.devices[index]
    if (!before || before.code !== after.code) return true
    if (before.status !== after.status || before.stale !== after.stale) return true
    if (JSON.stringify(before.metrics) !== JSON.stringify(after.metrics)) return true
  }
  return next.ts - previous.ts >= minIntervalMs
}

export function summarizeDevices(snapshot) {
  const counts = { total: 0, running: 0, stopped: 0, fault: 0, interlock: 0, offline: 0, stale: 0 }
  for (const device of snapshot?.devices || []) {
    counts.total += 1
    if (device.stale) counts.stale += 1
    if (device.status === 'RUNNING') counts.running += 1
    else if (device.status === 'STOPPED') counts.stopped += 1
    else if (device.status === 'FAULT' || device.status === 'ALARM') counts.fault += 1
    else if (device.status === 'INTERLOCK') counts.interlock += 1
    else counts.offline += 1
  }
  return counts
}
