/**
 * Central business bridge for the continuous-factory web model.
 *
 * The model package identifies equipment by node/Equipment_ID names, while the
 * telemetry API uses `deviceCode`. The v43 line (models/continuous-factory-web/
 * v43-process.json) has neither pumps nor a silo, so the associations below are
 * explicitly marked as inferred. Do not promote an inferred mapping to a live
 * control binding without an upstream/backend contract that confirms the same
 * physical equipment.
 */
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
  process: '托盘上料 → 滚筒输送 → 铣削加工 → 机械臂取放 → 视觉复核',
} as const

/** v43 主流程 79.17 s 的五道工序，顺序与 v43-process.json 的 stages 一致。 */
export const CONTINUOUS_PAGE_STAGES = [
  { name: '托盘上料', code: 'FEEDER_001' },
  { name: '滚筒输送', code: 'CONVEYOR_001' },
  { name: '铣削加工', code: 'MOTOR_001' },
  { name: '机械臂取放', code: 'ROBOT_001' },
  { name: '视觉复核', code: 'VISION_001' },
] as const

/** New display names for telemetry devices retained under the existing contract. */
export const CONTINUOUS_DEVICE_LABELS: Record<string, string> = {
  FEEDER_001: '托盘阵列上料单元',
  CONVEYOR_001: '滚筒输送线（16 段）',
  MOTOR_001: '铣削主轴与工作台驱动',
  VISION_001: '在线视觉复核单元',
  ROBOT_001: '六轴机械臂取放单元',
  PACKER_001: '下料与横移出料单元',
  FEEDER_002: '配套件上料单元',
  CONVEYOR_002: '支线输送单元',
  MOTOR_002: '滚筒驱动电机',
  WEIGH_002: '在线称重复核单元',
  SORTER_002: '成品分流单元',
  PACKER_002: '入库与结单单元',
}

/**
 * Inferred business associations to v43 model equipment. These are for labels,
 * navigation and highlighting only; they must not be treated as safety or
 * command bindings.
 */
export const INFERRED_EQUIPMENT_DEVICE_MAPPINGS: ContinuousEquipmentMapping[] = [
  { equipmentId: 'TRAY_FEED_009', modelLabel: '托盘工件阵列上料', station: '01 托盘上料', deviceCodes: ['FEEDER_001'], confidence: 'inferred', note: '按上料语义关联，缺少上游点位契约' },
  { equipmentId: 'ARM_A', modelLabel: '六轴机械臂 A 取件', station: '01 取件', deviceCodes: ['FEEDER_001'], confidence: 'inferred', note: '机械臂取件与上料工位共用工位语义' },
  { equipmentId: 'GATE_STOPPER', modelLabel: '闸门与挡停机构', station: '02 放行', deviceCodes: ['CONVEYOR_001'], confidence: 'inferred', note: '按输送放行语义关联' },
  { equipmentId: '滚筒输送线_16段', modelLabel: '16 段滚筒输送线', station: '02 输送', deviceCodes: ['CONVEYOR_001'], confidence: 'inferred', note: '按输送语义关联' },
  { equipmentId: 'GG-ASM_AF0_ASM', modelLabel: '铣削加工中心', station: '03 装夹与铣削', deviceCodes: ['MOTOR_001'], confidence: 'inferred', note: '按主轴/工作台驱动语义关联' },
  { equipmentId: 'RIG_C', modelLabel: '六轴机械臂 C 取放', station: '04 取件转运', deviceCodes: ['ROBOT_001'], confidence: 'inferred', note: '按取放动作语义关联' },
  { equipmentId: 'VIS_SCAN_LINE', modelLabel: '在线视觉扫描', station: '05 视觉复核', deviceCodes: ['VISION_001'], confidence: 'inferred', note: '按在线检测语义关联' },
]

/** Model equipment without a defensible deviceCode association in the current contracts. */
export const UNMAPPED_MODEL_EQUIPMENT_IDS = [
  'Valve_4', 'Service_Piston_Part__Feature044', 'Service_Piston_Part__Feature082',
  'Flow_horizontal_return_1', 'Flow_horizontal_return_2', 'Flow_horizontal_return_3',
  'Hall_Fan_排风机轮毂', 'GS-260MS_机床', '21-000 General Assembly', 'AQA-021-A01-',
  'ESTOP_POST_001', 'ESTOP_POST_002', 'facility', 'utilities',
] as const

/** Model facility-region IDs; these are intentionally not business devices. */
export const MODEL_FACILITY_REGION_IDS = [
  'hall_back', 'hall_end_left', 'hall_end_right', 'hall_band', 'office_block',
  'office_entrance', 'gable_left', 'gable_right', 'fascia', 'canopy', 'roof_seam',
  'roof_monitor', 'wall_light', 'downpipe', 'floor_slab', 'plinth', 'bollard',
] as const

/** Telemetry devices that cannot be assigned one-to-one to a model Equipment_ID. */
export const UNMAPPED_DEVICE_CODES = [
  'FEEDER_002', 'CONVEYOR_002', 'MOTOR_002', 'WEIGH_002',
  'SORTER_002', 'PACKER_001', 'PACKER_002',
] as const

export const equipmentMappingByDeviceCode = new Map<string, ContinuousEquipmentMapping[]>()
for (const mapping of INFERRED_EQUIPMENT_DEVICE_MAPPINGS) {
  for (const code of mapping.deviceCodes) {
    equipmentMappingByDeviceCode.set(code, [...(equipmentMappingByDeviceCode.get(code) || []), mapping])
  }
}

export const continuousDeviceLabel = (deviceCode: string, fallback = '') => CONTINUOUS_DEVICE_LABELS[deviceCode] || fallback || deviceCode
