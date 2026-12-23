import { BATCH_SIZE, RESERVE_CAPACITY, WAREHOUSE_CAPACITY, warehouseState } from '../../../../models/continuous-factory-web/warehouse-motion.js'

export const FACTORY_MODEL_VERSION = 'v46'

export type MappingConfidence = 'confirmed' | 'inferred' | 'unmapped'

export type ContinuousEquipmentMapping = {
  equipmentId: string
  modelLabel: string
  station: string
  deviceCodes: string[]
  confidence: MappingConfidence
  note: string
}

export const CONTINUOUS_LINE = {
  displayCode: 'LINE_001 + LINE_002',
  name: '精密机电连续制造线',
  product: '精密轴件与驱动配套套件',
  process: '托盘上料 → 滚筒输送 → 取件与铣削 → 回送输送 → 视觉复核与出料 → 成品搬运入库',
} as const

export const CONTINUOUS_PAGE_STAGES = [
  { id: 'feed', name: '托盘上料', code: 'FEEDER_001', modelCode: 'FEEDER_001' },
  { id: 'conveyor', name: '滚筒输送', code: 'CONVEYOR_001', modelCode: 'CONVEYOR_001' },
  { id: 'machining', name: '取件与铣削', code: 'MOTOR_001', modelCode: 'CNC_001' },
  { id: 'return', name: '回送输送', code: 'CONVEYOR_001', modelCode: 'CONVEYOR_001' },
  { id: 'inspection', name: '视觉复核', code: 'VISION_001', modelCode: 'VISION_001' },
  { id: 'outfeed', name: '成品出料', code: null, modelCode: 'TRAY_OUT_001' },
  { id: 'logistics', name: '成品搬运入库', code: null, modelCode: 'AMR_001' },
] as const

/** 模拟器单机控制选择器的设备顺序。 */
export const CONTINUOUS_PROCESS_ORDER = [
  'FEEDER_001', 'CONVEYOR_001', 'MOTOR_001', 'ROBOT_001', 'VISION_001', 'PACKER_001',
  'FEEDER_002', 'CONVEYOR_002', 'MOTOR_002', 'WEIGH_002', 'SORTER_002', 'PACKER_002',
] as const

/** v46 业务设备与现有遥测点位的对应关系。 */
export const FACTORY_MODEL_DEVICES = [
  { code: 'FEEDER_001', name: '托盘阵列上料机', root: 'GG-ASM_AF0_ASM', telemetry: 'FEEDER_001' },
  { code: 'CONVEYOR_001', name: '滚筒输送线（16 段）', root: '滚筒输送线_16段', telemetry: 'CONVEYOR_001' },
  { code: 'CNC_001', name: '立式铣削中心（主轴 + 工作台）', root: '21-000 General Assembly', telemetry: 'MOTOR_001' },
  { code: 'ROBOT_001', name: '六轴机械臂 · 上料取件（A 机）', root: '六轴机械手装配体', telemetry: 'ROBOT_001' },
  { code: 'ROBOT_002', name: '六轴机械臂 · 加工上下料（C 机）', root: '六轴机械手装配体.003', telemetry: 'ROBOT_001' },
  { code: 'ROBOT_003', name: '六轴机械臂 · 检测下线（B 机）', root: '六轴机械手装配体.001', telemetry: 'ROBOT_001' },
  { code: 'VISION_001', name: '在线视觉复核单元', root: 'AQA-021-A01-', telemetry: 'VISION_001' },
  { code: 'TRAY_OUT_001', name: '成品出料托盘', root: 'TRAY_OUT_001', telemetry: null },
  { code: 'TRAY_LIFT_001', name: '空盘升降架', root: 'TRAY_LIFT_001', telemetry: null },
  { code: 'AMR_001', name: '成品搬运机器人', root: 'AMR_001', telemetry: null },
  { code: 'WAREHOUSE_001', name: '成品仓库', root: 'WAREHOUSE_001', telemetry: null },
  { code: 'STOPPER_001', name: '气动拦截挡停（近端）', root: 'GATE_STOPPER', telemetry: null },
  { code: 'STOPPER_002', name: '气动拦截挡停（视觉工位）', root: 'GATE_STOPPER_VIS', telemetry: null },
  { code: 'SAFETY_001', name: '急停柱、隔离围栏与防撞柱', root: 'ESTOP_POST_001/002', telemetry: null },
] as const

export const hasModelTelemetry = (code: string) => FACTORY_MODEL_DEVICES.some(device => device.telemetry === code)

/** New display names for telemetry devices retained under the existing contract. */
export const CONTINUOUS_DEVICE_LABELS: Record<string, string> = {
  FEEDER_001: '托盘阵列上料机',
  CONVEYOR_001: '滚筒输送线（16 段）',
  MOTOR_001: '立式铣削中心（主轴 + 工作台）',
  VISION_001: '在线视觉复核单元',
  ROBOT_001: '六轴机械臂取放单元',
  PACKER_001: '下料与横移出料',
  FEEDER_002: '配套件上料',
  CONVEYOR_002: '支线输送',
  MOTOR_002: '滚筒驱动电机',
  WEIGH_002: '在线称重复核',
  SORTER_002: '成品分流',
  PACKER_002: '入库与结单',
}

/**
 * Inferred business associations to the continuous factory model. These are for labels,
 * navigation and highlighting only; they must not be treated as safety or
 * command bindings.
 */
export const INFERRED_EQUIPMENT_DEVICE_MAPPINGS: ContinuousEquipmentMapping[] = [
  { equipmentId: 'GG-ASM_AF0_ASM', modelLabel: '托盘阵列上料机', station: '01 托盘上料', deviceCodes: ['FEEDER_001'], confidence: 'inferred', note: '上料机本体' },
  { equipmentId: 'TRAY_FEED_009', modelLabel: '料盘工件阵列（92 件）', station: '01 上料', deviceCodes: ['FEEDER_001'], confidence: 'inferred', note: '物料件，随上料机上报' },
  { equipmentId: '滚筒输送线_16段', modelLabel: '16 段滚筒输送线（16.3 m）', station: '02 输送', deviceCodes: ['CONVEYOR_001'], confidence: 'inferred', note: '输送主体；自身无动画，前端按 speed 驱动' },
  { equipmentId: 'GATE_STOPPER', modelLabel: '气动拦截挡停（近端）', station: '02 放行', deviceCodes: ['CONVEYOR_001'], confidence: 'inferred', note: '输送辅机，随输送线上报' },
  { equipmentId: 'GATE_STOPPER_VIS', modelLabel: '气动拦截挡停（视觉工位）', station: '05 视觉复核', deviceCodes: ['CONVEYOR_001'], confidence: 'inferred', note: '输送辅机，随输送线上报' },
  { equipmentId: '21-000 General Assembly', modelLabel: '立式铣削中心（主轴 + 工作台）', station: '03 铣削加工', deviceCodes: ['MOTOR_001'], confidence: 'inferred', note: '真实铣削中心；遥测码沿用 MOTOR_001' },
  { equipmentId: '六轴机械手装配体', modelLabel: '六轴机械臂 · 上料取件（A 机）', station: '01 取件', deviceCodes: ['ROBOT_001'], confidence: 'inferred', note: '3 台机械臂共用 ROBOT_001 遥测码' },
  { equipmentId: '六轴机械手装配体.003', modelLabel: '六轴机械臂 · 加工上下料（C 机）', station: '04 取件转运', deviceCodes: ['ROBOT_001'], confidence: 'inferred', note: '同一套 rig 复制，遥测未细分' },
  { equipmentId: '六轴机械手装配体.001', modelLabel: '六轴机械臂 · 检测下线（B 机）', station: '05 下线', deviceCodes: ['ROBOT_001'], confidence: 'inferred', note: '同一套 rig 复制，遥测未细分' },
  { equipmentId: 'AQA-021-A01-', modelLabel: '在线视觉复核单元（相机 ×3）', station: '05 视觉复核', deviceCodes: ['VISION_001'], confidence: 'inferred', note: '相机 + 环形光源 + 大理石台' },
]

export const LOGISTICS_MODEL_CODES: ReadonlySet<string> = new Set(['TRAY_OUT_001', 'TRAY_LIFT_001', 'AMR_001', 'WAREHOUSE_001'])

export function logisticsRuntime(conveyor: { timestamp?: string; metrics?: Record<string, unknown>; status: string } | undefined, lineStatus: string, now = Date.now()) {
  const timestamp = Date.parse(conveyor?.timestamp || '')
  const runtime = conveyor?.metrics?.runSeconds
  if (!conveyor || conveyor.status === 'OFFLINE' || !Number.isFinite(timestamp) || now - timestamp > 8000 ||
      typeof runtime !== 'number' || !Number.isFinite(runtime)) return undefined
  return runtime + (conveyor.status === 'RUNNING' && lineStatus !== 'FAULT' && lineStatus !== 'INTERLOCK' &&
    (conveyor.metrics?.mode ?? 'AUTO') === 'AUTO' ? Math.max(0, now - timestamp) / 1000 : 0)
}

export type LogisticsReading = { phase: string; metrics: { label: string; value: string }[] }

export type LogisticsState = ReturnType<typeof warehouseState>

export function logisticsState(runtime?: number): LogisticsState | undefined {
  return runtime !== undefined && Number.isFinite(runtime) && runtime >= 0 ? warehouseState(runtime) : undefined
}

export function logisticsReadings(runtime?: number): Record<string, LogisticsReading> {
  const state = logisticsState(runtime)
  return state ? logisticsReadingsFromState(state) : {}
}

export function logisticsReadingsFromState(state?: LogisticsState): Record<string, LogisticsReading> {
  if (!state) return {}
  return {
    TRAY_OUT_001: { phase: state.transfer < 5 ? '托盘集料' : '满盘已取走', metrics: [
      { label: '出料盘', value: state.filling + ' / ' + BATCH_SIZE + ' 件' },
    ] },
    TRAY_LIFT_001: { phase: state.reservePhase, metrics: [
      { label: '备盘', value: state.reserves + ' / ' + RESERVE_CAPACITY + ' 盘' },
    ] },
    AMR_001: { phase: state.transfer > 0 ? state.phase : '等待满盘', metrics: [
      { label: '当前批次', value: String(state.batch + 1) },
    ] },
    WAREHOUSE_001: { phase: state.phase, metrics: [
      { label: '模拟在库', value: state.stored + ' / ' + WAREHOUSE_CAPACITY + ' 盘' },
      { label: '累计入库', value: state.received + ' 盘' },
    ] },
  }
}

export const equipmentMappingByDeviceCode = new Map<string, ContinuousEquipmentMapping[]>()
for (const mapping of INFERRED_EQUIPMENT_DEVICE_MAPPINGS) {
  for (const code of mapping.deviceCodes) {
    equipmentMappingByDeviceCode.set(code, [...(equipmentMappingByDeviceCode.get(code) || []), mapping])
  }
}

export const continuousDeviceLabel = (deviceCode: string, fallback = '') => CONTINUOUS_DEVICE_LABELS[deviceCode] || fallback || deviceCode
