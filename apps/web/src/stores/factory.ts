import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { Client, type IMessage } from '/node_modules/@stomp/stompjs/esm6/index.js'
import { api } from '../services/api'

export type Telemetry = { deviceCode: string; deviceType: string; status: string; metrics: Record<string, any>; timestamp: string; lineCode?: string }
export type DeviceRecord = { deviceCode: string; deviceName: string; deviceType: string; lineCode: string; status: string; modelNode?: string }
export type DeviceView = DeviceRecord & { metrics: Record<string, any>; timestamp: string }
export type Alarm = { id: number; deviceCode: string; level: string; title: string; message: string; status: string; createdAt: string }
export type CommandAck = { lineCode: string; deviceCode: string; command: string; accepted: boolean; code: string; reason: string; mode: string; timestamp: string }
export type LineInfo = { code: string; name: string; product: string; color: string; capacity: number; shift: string }

/** 遥测超过该时长没有更新就判定设备离线（模拟器默认 1 秒一帧）。 */
export const STALE_TELEMETRY_MS = 8000

export const lines: LineInfo[] = [
  { code: 'LINE_001', name: '智能装配一线', product: '精密驱动组件', color: '#1ba6a6', capacity: 860, shift: 'A 班' },
  { code: 'LINE_002', name: '分拣包装二线', product: '标准包装单元', color: '#3d7bd9', capacity: 720, shift: 'A 班' },
  { code: 'LINE_003', name: '柔性制造三线', product: '定制机械模组', color: '#d79b39', capacity: 540, shift: 'B 班' },
]

export const lineEquipmentTypes: Record<string, string[]> = {
  LINE_001: ['FEEDER', 'CONVEYOR', 'MOTOR', 'VISION', 'ROBOT', 'PACKER'],
  LINE_002: ['FEEDER', 'CONVEYOR', 'MOTOR', 'WEIGH', 'SORTER', 'PACKER'],
  LINE_003: ['FEEDER', 'CONVEYOR', 'MOTOR', 'VISION', 'ROBOT', 'PALLETIZER'],
}
export const safetyEquipmentTypes = ['PHOTOELECTRIC', 'PRESSURE', 'METAL_DETECTOR', 'LIGHT_CURTAIN', 'SMOKE', 'HEAT', 'GAS', 'POWER_MONITOR', 'LEAKAGE', 'SAFETY_PLC']

export const deviceNames: Record<string, string> = {
  FEEDER: '自动上料机', CONVEYOR: '主输送机', MOTOR: '驱动电机', TEMP: '温度传感器', PHOTO: '光电传感器',
  VISION: '视觉检测机', ROBOT: '六轴装配机器人', WEIGH: '动态称重机', SORTER: '伺服分拣机', PACKER: '自动封装机', PALLETIZER: '码垛工作站',
}

export const useFactoryStore = defineStore('factory', () => {
  const records = ref<DeviceRecord[]>([])
  const telemetry = ref<Record<string, Telemetry>>({})
  const alarms = ref<Alarm[]>([])
  const connected = ref(false)
  const initialized = ref(false)
  const selectedLine = ref('LINE_001')
  const events = ref<{ id: number; time: string; text: string; type: string }[]>([])
  const commandAcks = ref<Record<string, CommandAck>>({})
  const clock = ref(Date.now())
  let eventId = 0
  let client: Client | undefined
  let polling: number | undefined
  let clockTimer: number | undefined

  const devices = computed<DeviceView[]>(() => records.value.map(record => {
    const live = telemetry.value[record.deviceCode]
    if (!live) return { ...record, status: 'OFFLINE', metrics: {}, timestamp: '' }
    const stamped = Date.parse(live.timestamp)
    const stale = !Number.isNaN(stamped) && clock.value - stamped > STALE_TELEMETRY_MS
    return { ...record, ...live, status: stale ? 'OFFLINE' : live.status, lineCode: live.lineCode || record.lineCode }
  }))
  const belongsToConfiguredLine = (device: DeviceRecord | Telemetry, code: string) => device.lineCode === code && lineEquipmentTypes[code]?.includes(device.deviceType)
  const lineDevices = computed(() => devices.value.filter(device => belongsToConfiguredLine(device, selectedLine.value) && telemetry.value[device.deviceCode]))
  const safetyDevices = computed(() => devices.value.filter(device => device.lineCode === selectedLine.value && safetyEquipmentTypes.includes(device.deviceType) && telemetry.value[device.deviceCode]))
  const safetyController = computed(() => safetyDevices.value.find(device => device.deviceType === 'SAFETY_PLC'))
  const currentLine = computed(() => lines.find(line => line.code === selectedLine.value) || lines[0])
  const lineStatus = (code: string) => {
    const group = devices.value.filter(device => belongsToConfiguredLine(device, code) && telemetry.value[device.deviceCode])
    if (!group.length || group.every(device => device.status === 'OFFLINE')) return 'OFFLINE'
    if (group.some(device => device.status === 'FAULT')) return 'FAULT'
    if (group.some(device => device.status === 'INTERLOCK')) return 'INTERLOCK'
    if (group.some(device => device.status === 'RUNNING')) return 'RUNNING'
    return 'STOPPED'
  }
  const lineMetrics = (code: string) => {
    const group = devices.value.filter(device => device.lineCode === code)
    const conveyor = group.find(device => device.deviceType === 'CONVEYOR')
    const motor = group.find(device => device.deviceType === 'MOTOR')
    return { output: conveyor?.metrics?.productCount || 0, speed: conveyor?.metrics?.speed || 0, temperature: motor?.metrics?.temperature || '--' }
  }

  function update(data: Telemetry) {
    let record = records.value.find(item => item.deviceCode === data.deviceCode)
    if (!record) {
      record = { deviceCode: data.deviceCode, deviceName: (data as any).deviceName || `${deviceNames[data.deviceType] || data.deviceType} ${data.lineCode?.slice(-1) || ''}`, deviceType: data.deviceType, lineCode: data.lineCode || 'LINE_001', status: data.status }
      records.value.push(record)
    }
    const previous = telemetry.value[data.deviceCode]
    if (!data.lineCode) data.lineCode = record?.lineCode
    if (!previous || previous.status !== data.status) {
      events.value.unshift({ id: ++eventId, time: new Date().toLocaleTimeString('zh-CN', { hour12: false }), text: `${record?.deviceName || data.deviceCode} 状态变为 ${statusLabel(data.status)}`, type: data.status })
      events.value = events.value.slice(0, 8)
    }
    telemetry.value[data.deviceCode] = data
  }

  async function refreshAlarms() { try { alarms.value = (await api.get('/api/alarms?status=OPEN')).data } catch { alarms.value = [] } }
  async function init() {
    if (initialized.value) return
    initialized.value = true
    try { records.value = (await api.get('/api/devices')).data } catch { records.value = fallbackDevices() }
    await refreshAlarms()
    polling = window.setInterval(refreshAlarms, 5000)
    clockTimer = window.setInterval(() => { clock.value = Date.now() }, 1000)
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
  const lastCommandAck = (lineCode: string) => commandAcks.value[lineCode]
  async function command(lineCode: string, commandName: string) {
    const conveyor = devices.value.find(device => device.lineCode === lineCode && device.deviceType === 'CONVEYOR')
    if (!conveyor) throw new Error('未找到生产线主输送设备')
    await api.post(`/api/devices/${lineCode}/${conveyor.deviceCode}/command`, { command: commandName })
  }
  async function deviceCommand(lineCode: string, deviceCode: string, commandName: string) {
    await api.post(`/api/devices/${lineCode}/${deviceCode}/command`, { command: commandName })
  }
  async function resolveAlarm(id: number) { await api.post(`/api/alarms/${id}/resolve`); await refreshAlarms() }
  function destroy() { client?.deactivate(); if (polling) window.clearInterval(polling); if (clockTimer) window.clearInterval(clockTimer); initialized.value = false }
  return { records, devices, lineDevices, safetyDevices, safetyController, telemetry, alarms, commandAcks, connected, initialized, selectedLine, currentLine, events, init, destroy, lineStatus, lineMetrics, command, deviceCommand, refreshAlarms, resolveAlarm, lastCommandAck }
})

export const statusLabel = (status?: string) => ({ RUNNING: '运行中', STOPPED: '已停止', FAULT: '故障', ALARM: '异常报警', INTERLOCK: '联锁动作', MAINTENANCE: '维护中', OFFLINE: '离线' }[status || ''] || '离线')
export const metricName = (key: string) => ({ speed: '运行速度', productCount: '累计产量', temperature: '温度', current: '工作电流', detected: '物料检测', passRate: '合格率', pressure: '气压', cycleTime: '节拍', weight: '重量', power: '功率', mode: '运行模式', faultSource: '故障源', lineInterlocked: '整线联锁', blocked: '遮挡状态', responseMs: '响应时间', load: '皮带负载', threshold: '报警阈值', metalDetected: '金属检测', sensitivity: '检测灵敏度', safetyLevel: '安全等级', smoke: '烟雾浓度', lel: '可燃气体浓度', voltage: '供电电压', frequency: '供电频率', upsActive: '备用电源', stateSaved: '状态已保存', leakageCurrent: '漏电电流', tripThreshold: '跳闸阈值', rcdTripped: '漏电保护动作', safetyEvent: '安全事件', priority: '安全优先级', interlockActive: '联锁动作', mainPower: '主电源', manualResetRequired: '需要人工复位', alarmHorn: '声光报警', fireExhaust: '消防排风', sprinkler: '喷淋系统', speedLimit: '速度限制', humanProtectionBypassable: '人身保护可旁路', jogOnly: '点动模式', processInterlockBypass: '工艺联锁旁路', manualNextDevice: '手动下一工序', processGate: '工艺放行规则', cause: '异常原因', overheatActive: '电机过热', jogRemainingMs: '点动剩余', manualCycleCount: '手动轮次', lastCommand: '最近指令', lastCommandReason: '指令结果' }[key] || key)
export const metricUnit = (key: string, type?: string) => key === 'speed' ? (type === 'MOTOR' ? 'rpm' : 'm/s') : ({ productCount: '件', temperature: '°C', current: 'A', passRate: '%', pressure: 'MPa', cycleTime: 's', weight: 'kg', power: 'kW', jogRemainingMs: 'ms' }[key] || '')

function fallbackDevices(): DeviceRecord[] {
  return lines.flatMap((line, index) => lineEquipmentTypes[line.code].map(type => ({ deviceCode: `${type}_00${index + 1}`, deviceName: `${deviceNames[type]} ${index + 1}`, deviceType: type, lineCode: line.code, status: 'STOPPED' })))
}
