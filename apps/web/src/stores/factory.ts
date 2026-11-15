import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { Client, type IMessage } from '/node_modules/@stomp/stompjs/esm6/index.js'
import { api } from '../services/api'

export type Telemetry = { deviceCode: string; deviceName?: string; deviceType: string; status: string; metrics: Record<string, any>; timestamp: string; lineCode?: string }
export type TelemetryHistoryPoint = { timestamp: string; status: string; metrics: Record<string, any> }
export type DeviceRecord = { deviceCode: string; deviceName: string; deviceType: string; lineCode: string; status: string; modelNode?: string }
export type DeviceView = DeviceRecord & { metrics: Record<string, any>; timestamp: string }
export type Alarm = { id: number; deviceCode: string; level: string; title: string; message: string; status: string; createdAt: string }
export type CommandAck = { lineCode: string; deviceCode: string; command: string; accepted: boolean; code: string; reason: string; mode: string; timestamp: string }
export type LineInfo = { code: string; sourceLines: string[]; displayCode: string; name: string; product: string; color: string; capacity: number; shift: string }

export const lines: LineInfo[] = [
  { code: 'LINE_001', sourceLines: ['LINE_001', 'LINE_002'], displayCode: 'LINE_001 + LINE_002', name: '压印分拣包装一线', product: '压印包装件', color: '#0f8989', capacity: 1580, shift: 'A 班' },
]
export const visibleLineCodes = new Set(lines.flatMap(line => line.sourceLines))

export const lineEquipmentTypes: Record<string, string[]> = {
  LINE_001: ['FEEDER', 'CONVEYOR', 'MOTOR', 'VISION', 'ROBOT', 'PACKER'],
  LINE_002: ['FEEDER', 'CONVEYOR', 'MOTOR', 'WEIGH', 'SORTER', 'PACKER'],
}
const productionEquipmentTypes = new Set(Object.values(lineEquipmentTypes).flat())
export const safetyEquipmentTypes = ['PHOTOELECTRIC', 'PRESSURE', 'METAL_DETECTOR', 'LIGHT_CURTAIN', 'SMOKE', 'HEAT', 'GAS', 'POWER_MONITOR', 'LEAKAGE', 'SAFETY_PLC']

/** 遥测超过该时长没有更新就判定设备离线（模拟器默认 1 秒一帧）。 */
export const STALE_TELEMETRY_MS = 8000

/** 只保留数值型、会随时间变化的遥测指标。状态、模式、布尔量和阈值等静态字段不进入趋势图。 */
export const dynamicMetricKeys = new Set(['speed', 'productCount', 'temperature', 'current', 'power', 'cycleTime', 'passRate', 'pressure', 'weight', 'load', 'responseMs', 'smoke', 'lel', 'voltage', 'frequency', 'leakageCurrent', 'jogRemainingMs'])
export const isDynamicMetric = (key: string, value: unknown): value is number => typeof value === 'number' && Number.isFinite(value) && dynamicMetricKeys.has(key)

export const deviceNames: Record<string, string> = {
  FEEDER: '自动上料机', CONVEYOR: '主输送机', MOTOR: '驱动电机', TEMP: '温度传感器', PHOTO: '光电传感器',
  VISION: '压印质检机', ROBOT: '压印成型单元', WEIGH: '动态称重机', SORTER: '自动分拣机', PACKER: '自动包装机', PALLETIZER: '码垛工作站',
  PHOTOELECTRIC: '异物光电传感器', PRESSURE: '皮带压力传感器', METAL_DETECTOR: '金属探测器', LIGHT_CURTAIN: '安全光栅',
  SMOKE: '烟雾探测器', HEAT: '消防温感探测器', GAS: '可燃气体探测器', POWER_MONITOR: '供电质量监测器',
  LEAKAGE: '漏电保护器', SAFETY_PLC: '安全联锁控制器',
}

const deviceDisplayNames: Record<string, string> = {
  FEEDER_001: '压印上料机', CONVEYOR_001: '压印输送机', MOTOR_001: '压印驱动电机',
  VISION_001: '压印质检机', ROBOT_001: '压印成型单元', PACKER_001: '压印收料机',
  FEEDER_002: '分拣上料机', CONVEYOR_002: '分拣输送机', MOTOR_002: '分拣驱动电机',
  WEIGH_002: '成品称重机', SORTER_002: '自动分拣机', PACKER_002: '分拣包装机',
}

export function deviceDisplayName(deviceCode: string, fallback: string, deviceType: string) {
  return deviceDisplayNames[deviceCode] || fallback || deviceNames[deviceType] || deviceCode
}

const sourceLinesFor = (lineCode: string) => lines.find(line => line.code === lineCode)?.sourceLines || [lineCode]
const normalizeRecord = (record: DeviceRecord): DeviceRecord => ({ ...record, deviceName: deviceDisplayName(record.deviceCode, record.deviceName, record.deviceType) })

export const useFactoryStore = defineStore('factory', () => {
  const records = ref<DeviceRecord[]>([])
  const telemetry = ref<Record<string, Telemetry>>({})
  const telemetryHistory = ref<Record<string, TelemetryHistoryPoint[]>>({})
  const alarms = ref<Alarm[]>([])
  const connected = ref(false)
  const initialized = ref(false)
  const stableLineStatuses = ref<Record<string, string>>({})
  const pendingLineStatuses = ref<Record<string, { candidate: string; count: number }>>({})
  const selectedLine = ref('LINE_001')
  const events = ref<{ id: number; time: string; text: string; type: string }[]>([])
  const commandAcks = ref<Record<string, CommandAck>>({})
  const clock = ref(Date.now())
  let eventId = 0
  let client: Client | undefined
  let polling: number | undefined
  let clockTimer: number | undefined

  const devices = computed<DeviceView[]>(() => records.value
    .filter(record => visibleLineCodes.has(record.lineCode))
    .map(record => {
      const live = telemetry.value[record.deviceCode]
      const deviceName = deviceDisplayName(record.deviceCode, live?.deviceName || record.deviceName, record.deviceType)
      if (!live) return { ...record, deviceName, status: 'OFFLINE', metrics: {}, timestamp: '' }
      const stamped = Date.parse(live.timestamp)
      const stale = !Number.isNaN(stamped) && clock.value - stamped > STALE_TELEMETRY_MS
      return { ...record, ...live, deviceName, status: stale ? 'OFFLINE' : live.status, lineCode: live.lineCode || record.lineCode }
    }))
  const belongsToConfiguredLine = (device: DeviceRecord | Telemetry, code: string) => sourceLinesFor(code).includes(device.lineCode || '') && productionEquipmentTypes.has(device.deviceType)
  const lineDevices = computed(() => devices.value.filter(device => belongsToConfiguredLine(device, selectedLine.value) && telemetry.value[device.deviceCode]))
  const safetyDevices = computed(() => {
    const byType = new Map<string, DeviceView>()
    for (const device of devices.value) {
      if (!sourceLinesFor(selectedLine.value).includes(device.lineCode) || !safetyEquipmentTypes.includes(device.deviceType) || !telemetry.value[device.deviceCode]) continue
      const current = byType.get(device.deviceType)
      if (!current || (current.status === 'RUNNING' && device.status !== 'RUNNING')) byType.set(device.deviceType, device)
    }
    return [...byType.values()]
  })
  const safetyControllers = computed(() => devices.value.filter(device => sourceLinesFor(selectedLine.value).includes(device.lineCode) && device.deviceType === 'SAFETY_PLC' && telemetry.value[device.deviceCode]))
  const safetyController = computed(() => safetyControllers.value.find(device => device.status !== 'RUNNING') || safetyControllers.value[0])
  const currentLine = computed(() => lines.find(line => line.code === selectedLine.value) || lines[0])
  const rawLineStatus = (code: string) => {
    const group = devices.value.filter(device => belongsToConfiguredLine(device, code) && telemetry.value[device.deviceCode])
    if (!group.length || group.every(device => device.status === 'OFFLINE')) return 'OFFLINE'
    if (group.some(device => device.status === 'FAULT')) return 'FAULT'
    if (group.some(device => device.status === 'INTERLOCK')) return 'INTERLOCK'
    if (group.some(device => device.status === 'RUNNING')) return 'RUNNING'
    return 'STOPPED'
  }
  const lineStatus = (code: string) => stableLineStatuses.value[code] || rawLineStatus(code)
  const stabilizeLineStatuses = () => {
    for (const line of lines) {
      const code = line.code
      const raw = rawLineStatus(code)
      const stable = stableLineStatuses.value[code]
      if (!stable) {
        stableLineStatuses.value = { ...stableLineStatuses.value, [code]: raw }
        continue
      }
      if (raw === stable) {
        if (pendingLineStatuses.value[code]) {
          const next = { ...pendingLineStatuses.value }
          delete next[code]
          pendingLineStatuses.value = next
        }
        continue
      }
      const pending = pendingLineStatuses.value[code]
      if (pending?.candidate === raw && pending.count >= 1) {
        stableLineStatuses.value = { ...stableLineStatuses.value, [code]: raw }
        const next = { ...pendingLineStatuses.value }
        delete next[code]
        pendingLineStatuses.value = next
      } else {
        pendingLineStatuses.value = {
          ...pendingLineStatuses.value,
          [code]: { candidate: raw, count: pending?.candidate === raw ? pending.count + 1 : 1 },
        }
      }
    }
  }
  const lineMetrics = (code: string) => {
    const sources = sourceLinesFor(code)
    const group = devices.value.filter(device => sources.includes(device.lineCode))
    const output = sources.reduce((sum, source) => {
      const outputDevice = group.find(device => device.lineCode === source && device.deviceType === 'PACKER') || group.find(device => device.lineCode === source && device.deviceType === 'CONVEYOR')
      return sum + Number(outputDevice?.metrics?.productCount || 0)
    }, 0)
    const conveyors = group.filter(device => device.deviceType === 'CONVEYOR' && telemetry.value[device.deviceCode])
    const motors = group.filter(device => device.deviceType === 'MOTOR' && telemetry.value[device.deviceCode])
    const speed = conveyors.length ? conveyors.reduce((sum, device) => sum + Number(device.metrics?.speed || 0), 0) / conveyors.length : 0
    const temperature = motors.length ? motors.reduce((sum, device) => sum + Number(device.metrics?.temperature || 0), 0) / motors.length : null
    return { output: Math.round(output), speed: Number(speed.toFixed(3)), temperature: temperature == null ? '--' : Number(temperature.toFixed(1)) }
  }

  // —— 连续工艺页面使用的效率/健康度派生指标（与 master 新版组件兼容）——
  const healthWeight = (status: string) => ({ RUNNING: 100, STOPPED: 75, MAINTENANCE: 65, ALARM: 45, FAULT: 20, INTERLOCK: 20, OFFLINE: 0 }[status] ?? 0)
  const liveDevices = computed(() => devices.value.filter(device => telemetry.value[device.deviceCode]))
  const onlineRate = computed(() => devices.value.length
    ? Number((liveDevices.value.filter(device => device.status !== 'OFFLINE').length / devices.value.length * 100).toFixed(1))
    : 0)
  const productionDevices = computed(() => devices.value.filter(device => productionEquipmentTypes.has(device.deviceType)))
  const runningProduction = computed(() => productionDevices.value.filter(device => device.status === 'RUNNING'))
  const availabilityRate = computed(() => productionDevices.value.length
    ? Number((runningProduction.value.length / productionDevices.value.length * 100).toFixed(1))
    : 0)
  const performanceRate = computed(() => {
    const speeds = devices.value.filter(device => device.deviceType === 'CONVEYOR' && telemetry.value[device.deviceCode]).map(device => Number(device.metrics?.speed || 0)).filter(value => value > 0)
    if (!speeds.length) return null
    return Number((Math.min(100, speeds.reduce((sum, value) => sum + value, 0) / speeds.length / 1.7 * 100)).toFixed(1))
  })
  const passRate = computed<number | null>(() => {
    const rates = devices.value.filter(device => device.deviceType === 'VISION' && telemetry.value[device.deviceCode]).map(device => Number(device.metrics?.passRate)).filter(value => Number.isFinite(value))
    return rates.length ? Number((rates.reduce((sum, value) => sum + value, 0) / rates.length).toFixed(2)) : null
  })
  const oeeRate = computed(() => {
    const quality = passRate.value ?? 0
    return Number((availabilityRate.value * (performanceRate.value ?? 0) * quality / 10000).toFixed(1))
  })
  const planAchievement = computed(() => {
    const line = lines[0]
    return line && line.capacity ? Math.min(100, Math.round(lineMetrics(line.code).output / line.capacity * 100)) : 0
  })
  const healthScore = computed(() => devices.value.length
    ? Math.round(devices.value.reduce((sum, device) => sum + healthWeight(device.status), 0) / devices.value.length)
    : 100)
  const segmentScore = (lineCode: string) => {
    const group = devices.value.filter(device => device.lineCode === lineCode && productionEquipmentTypes.has(device.deviceType))
    return group.length ? Math.round(group.reduce((sum, device) => sum + healthWeight(device.status), 0) / group.length) : 0
  }

  // —— 开发预览：本地模拟遥测（localStorage.dt_mock === '1'，或开发模式的 ?demo=1）——
  // 仅用于没有后端/模拟器时检查页面展示，不参与生产链路。
  let mockTimer: number | undefined
  const mockEnabled = () => localStorage.getItem('dt_mock') === '1'
  function startMockTelemetry() {
    let tickIndex = 0
    const output: Record<string, number> = { LINE_001: 268, LINE_002: 214 }
    const jitter = (base: number, spread: number) => Number((base + (Math.random() - .5) * spread).toFixed(2))
    const processMetricsFor = (type: string, lineCode: string): Record<string, any> => {
      output[lineCode] += type === 'CONVEYOR' ? (lineCode === 'LINE_001' ? 3 : 2) : 0
      return ({
        CONVEYOR: { speed: jitter(1.65, .12), productCount: output[lineCode], cycleTime: jitter(4.4, .2) },
        MOTOR: { temperature: jitter(58, 3), current: jitter(5.6, .4), speed: jitter(1450, 24), power: jitter(3.7, .3) },
        FEEDER: { speed: jitter(29, 2), detected: true },
        VISION: { passRate: jitter(99.2, .25), detected: tickIndex % 3 !== 0 },
        ROBOT: { cycleTime: jitter(4.0, .18), pressure: jitter(.58, .02) },
        WEIGH: { weight: jitter(2.45, .04), passRate: 99.1 },
        SORTER: { cycleTime: jitter(2.8, .1), pressure: .6 },
        PACKER: { productCount: output[lineCode], cycleTime: jitter(5.4, .2) },
      } as Record<string, any>)[type] || { detected: true }
    }
    const safetyMetricsFor = (type: string): Record<string, any> => {
      const metrics: Record<string, any> = {
        PHOTOELECTRIC: { blocked: false, responseMs: 18 },
        PRESSURE: { load: jitter(34, 3), threshold: 70 },
        METAL_DETECTOR: { metalDetected: false, sensitivity: 92 },
        LIGHT_CURTAIN: { blocked: false, responseMs: 12, safetyLevel: 'Type 4' },
        SMOKE: { smoke: 3, threshold: 35 },
        HEAT: { temperature: 30, threshold: 68 },
        GAS: { lel: 1, threshold: 20 },
        POWER_MONITOR: { voltage: jitter(380, 2), frequency: 50, upsActive: false, stateSaved: false },
        LEAKAGE: { leakageCurrent: jitter(2.1, .3), tripThreshold: 30, rcdTripped: false },
        SAFETY_PLC: { mode: 'AUTO', safetyEvent: 'NONE', priority: 'P4', interlockActive: false, mainPower: true, upsActive: false, stateSaved: false, manualResetRequired: false, alarmHorn: false, fireExhaust: false, sprinkler: false, cause: '安全系统正常，全部回路待命' },
      }
      return metrics[type] || {}
    }
    const tick = () => {
      const now = new Date().toISOString()
      tickIndex += 1
      for (const [lineCode, types] of Object.entries(lineEquipmentTypes)) {
        types.forEach(type => {
          const code = `${type}_${lineCode.slice(-3)}`
          update({ deviceCode: code, deviceName: deviceDisplayName(code, '', type), deviceType: type, lineCode, status: 'RUNNING', metrics: processMetricsFor(type, lineCode), timestamp: now })
        })
      }
      for (const type of safetyEquipmentTypes) {
        const code = `${type}_001`
        update({ deviceCode: code, deviceName: deviceDisplayName(code, '', type), deviceType: type, lineCode: 'LINE_001', status: 'RUNNING', metrics: safetyMetricsFor(type), timestamp: now })
      }
    }
    connected.value = true
    tick()
    mockTimer = window.setInterval(tick, 1000)
  }

  function update(data: Telemetry) {
    if (data.lineCode && !visibleLineCodes.has(data.lineCode)) return
    let record = records.value.find(item => item.deviceCode === data.deviceCode)
    if (!record) {
      if (!data.lineCode || !visibleLineCodes.has(data.lineCode)) return
      record = { deviceCode: data.deviceCode, deviceName: deviceDisplayName(data.deviceCode, (data as any).deviceName || '', data.deviceType), deviceType: data.deviceType, lineCode: data.lineCode, status: data.status }
      records.value.push(record)
    }
    const previous = telemetry.value[data.deviceCode]
    if (!data.lineCode) data.lineCode = record.lineCode
    if (!visibleLineCodes.has(data.lineCode)) return
    record.deviceName = deviceDisplayName(data.deviceCode, record.deviceName, data.deviceType)
    if (!previous || previous.status !== data.status) {
      events.value.unshift({ id: ++eventId, time: new Date().toLocaleTimeString('zh-CN', { hour12: false }), text: `${record?.deviceName || data.deviceCode} 状态变为 ${statusLabel(data.status)}`, type: data.status })
      events.value = events.value.slice(0, 8)
    }
    telemetry.value[data.deviceCode] = data
    const points = telemetryHistory.value[data.deviceCode] || []
    points.push({ timestamp: data.timestamp, status: data.status, metrics: { ...data.metrics } })
    if (points.length > 180) points.splice(0, points.length - 180)
    telemetryHistory.value[data.deviceCode] = points
    stabilizeLineStatuses()
  }

  async function refreshAlarms() {
    try {
      const visibleDeviceCodes = new Set(records.value.map(record => record.deviceCode))
      const data = (await api.get('/api/alarms?status=OPEN')).data as Alarm[]
      alarms.value = data.filter(alarm => visibleDeviceCodes.has(alarm.deviceCode))
    } catch { alarms.value = [] }
  }
  async function init() {
    if (initialized.value) return
    initialized.value = true
    try {
      records.value = (await api.get('/api/devices')).data
        .filter((record: DeviceRecord) => visibleLineCodes.has(record.lineCode))
        .map(normalizeRecord)
    } catch { records.value = fallbackDevices() }
    await refreshAlarms()
    polling = window.setInterval(refreshAlarms, 5000)
    clockTimer = window.setInterval(() => { clock.value = Date.now() }, 1000)
    if (mockEnabled()) { startMockTelemetry(); return }
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    client = new Client({ brokerURL: import.meta.env.VITE_WS_URL || `${protocol}//${location.host}/ws`, reconnectDelay: 3000 })
    client.onConnect = () => {
      connected.value = true
      client?.subscribe('/topic/telemetry', (message: IMessage) => update(JSON.parse(message.body)))
      client?.subscribe('/topic/command-ack', (message: IMessage) => {
        const ack = JSON.parse(message.body) as CommandAck
        if (ack?.lineCode) commandAcks.value = { ...commandAcks.value, [ack.lineCode]: ack }
      })
    }
    client.onWebSocketClose = () => { connected.value = false }
    client.activate()
  }
  async function command(lineCode: string, commandName: string) {
    const requests = sourceLinesFor(lineCode).map(sourceLine => {
      const conveyor = devices.value.find(device => device.lineCode === sourceLine && device.deviceType === 'CONVEYOR')
      if (!conveyor) throw new Error('未找到生产线主输送设备')
      return api.post(`/api/devices/${sourceLine}/${conveyor.deviceCode}/command`, { command: commandName })
    })
    await Promise.all(requests)
  }
  async function deviceCommand(lineCode: string, deviceCode: string, commandName: string) {
    const device = devices.value.find(item => item.deviceCode === deviceCode)
    await api.post(`/api/devices/${device?.lineCode || lineCode}/${deviceCode}/command`, { command: commandName })
  }
  async function resolveAlarm(id: number) { await api.post(`/api/alarms/${id}/resolve`); await refreshAlarms() }
  /** 回执按"源产线"下发（LINE_001 / LINE_002），展示线取其中最新的一条。 */
  const lastCommandAck = (lineCode: string) => sourceLinesFor(lineCode)
    .map(source => commandAcks.value[source])
    .filter((ack): ack is CommandAck => Boolean(ack))
    .sort((left, right) => (Date.parse(right.timestamp) || 0) - (Date.parse(left.timestamp) || 0))[0]
  function destroy() { client?.deactivate(); if (polling) window.clearInterval(polling); if (clockTimer) window.clearInterval(clockTimer); if (mockTimer) window.clearInterval(mockTimer); mockTimer = undefined; initialized.value = false }
  return { records, devices, lineDevices, safetyDevices, safetyControllers, safetyController, telemetry, telemetryHistory, alarms, commandAcks, connected, initialized, selectedLine, currentLine, events, onlineRate, availabilityRate, performanceRate, passRate, oeeRate, planAchievement, healthScore, segmentScore, init, destroy, lineStatus, lineMetrics, command, deviceCommand, refreshAlarms, resolveAlarm, lastCommandAck }
})

export const statusLabel = (status?: string) => ({ RUNNING: '运行中', STOPPED: '已停止', FAULT: '故障', ALARM: '异常报警', INTERLOCK: '联锁动作', MAINTENANCE: '维护中', OFFLINE: '离线' }[status || ''] || '离线')
export const metricName = (key: string) => ({ speed: '运行速度', productCount: '累计产量', temperature: '温度', current: '工作电流', detected: '物料检测', passRate: '合格率', pressure: '气压', cycleTime: '节拍', weight: '重量', power: '功率', mode: '运行模式', faultSource: '故障源', lineInterlocked: '整线联锁', blocked: '遮挡状态', responseMs: '响应时间', load: '皮带负载', threshold: '报警阈值', metalDetected: '金属检测', sensitivity: '检测灵敏度', safetyLevel: '安全等级', smoke: '烟雾浓度', lel: '可燃气体浓度', voltage: '供电电压', frequency: '供电频率', upsActive: '备用电源', stateSaved: '状态已保存', leakageCurrent: '漏电电流', tripThreshold: '跳闸阈值', rcdTripped: '漏电保护动作', safetyEvent: '安全事件', priority: '安全优先级', interlockActive: '联锁动作', mainPower: '主电源', manualResetRequired: '需要人工复位', alarmHorn: '声光报警', fireExhaust: '消防排风', sprinkler: '喷淋系统', speedLimit: '速度限制', humanProtectionBypassable: '人身保护可旁路', jogOnly: '点动模式', processInterlockBypass: '工艺联锁旁路', manualNextDevice: '手动下一工序', processGate: '工艺放行规则', cause: '异常原因', overheatActive: '电机过热', jogRemainingMs: '点动剩余', manualCycleCount: '手动轮次', lastCommand: '最近指令', lastCommandReason: '指令结果' }[key] || key)
export const metricUnit = (key: string, type?: string) => key === 'speed' ? (type === 'MOTOR' ? 'rpm' : 'm/s') : ({ productCount: '件', temperature: '°C', current: 'A', passRate: '%', pressure: 'MPa', cycleTime: 's', weight: 'kg', power: 'kW', jogRemainingMs: 'ms' }[key] || '')

function fallbackDevices(): DeviceRecord[] {
  return lines.flatMap((line, index) => lineEquipmentTypes[line.code].map(type => ({ deviceCode: `${type}_00${index + 1}`, deviceName: `${deviceNames[type]} ${index + 1}`, deviceType: type, lineCode: line.code, status: 'STOPPED' })))
}
