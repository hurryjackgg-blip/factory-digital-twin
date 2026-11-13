/**
 * Central business bridge for the continuous-factory web model.
 *
 * The model package identifies equipment with `Equipment_ID` values, while the
 * current telemetry API uses `deviceCode`. There is no shared identifier in the
 * delivered contracts, so mappings below are explicitly marked as inferred.
 * Do not promote an inferred mapping to a live control binding without an
 * upstream/backend contract that confirms the same physical equipment.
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
  process: '料仓分度 → 桁架取料 → 七工位装配 → 配套检测 → 分流入库',
} as const

export const CONTINUOUS_PAGE_STAGES = [
  { name: '料仓分度', code: 'FEEDER_001' },
  { name: '桁架取料', code: 'CONVEYOR_001' },
  { name: '七工位装配', code: 'ROBOT_001' },
  { name: '装配检测', code: 'VISION_001' },
  { name: '配套终检', code: 'WEIGH_002' },
  { name: '分流入库', code: 'PACKER_002' },
] as const

/** New display names for telemetry devices retained under the existing contract. */
export const CONTINUOUS_DEVICE_LABELS: Record<string, string> = {
  FEEDER_001: '料仓与桁架取料单元',
  CONVEYOR_001: '主线输送单元',
  MOTOR_001: '泵样机测试单元',
  VISION_001: '七工位装配检测单元',
  ROBOT_001: '装配定位工作站',
  PACKER_001: '成品分流入库单元',
  FEEDER_002: '配套件上料单元',
  CONVEYOR_002: '支线输送单元',
  MOTOR_002: '循环泵测试单元',
  WEIGH_002: '精密称重复核单元',
  SORTER_002: '配套分流单元',
  PACKER_002: '入库与结单单元',
}

/**
 * Inferred business associations. These are for labels, navigation and
 * highlighting only; they must not be treated as safety or command bindings.
 */
export const INFERRED_EQUIPMENT_DEVICE_MAPPINGS: ContinuousEquipmentMapping[] = [
  { equipmentId: 'process_transfer', modelLabel: '连续物料与桁架交接', station: '主线物流', deviceCodes: ['CONVEYOR_001'], confidence: 'inferred', note: '按输送/交接语义关联，缺少上游点位契约' },
  { equipmentId: 'cad_silo', modelLabel: '16 工位循环料仓', station: '01–02 料仓分度/取料', deviceCodes: ['FEEDER_001'], confidence: 'inferred', note: '按上料与取料语义关联' },
  { equipmentId: 'cad_assembly', modelLabel: '七工位封闭装配单元', station: '03–09 装配', deviceCodes: ['ROBOT_001'], confidence: 'inferred', note: '按装配工位语义关联' },
  { equipmentId: 'ur5', modelLabel: 'UR5 在线扫描工位', station: '15 主线扫描', deviceCodes: ['VISION_001'], confidence: 'inferred', note: '按在线检测语义关联' },
  { equipmentId: 'inspection', modelLabel: '在线终检工位', station: '17 终检与横移', deviceCodes: ['WEIGH_002'], confidence: 'inferred', note: '按终检/复核语义关联' },
  { equipmentId: 'cad_belt', modelLabel: '成品输送与分流皮带', station: '18–19 输送入库', deviceCodes: ['CONVEYOR_002', 'SORTER_002'], confidence: 'inferred', note: '按输送与分流语义关联' },
  { equipmentId: 'outfeed', modelLabel: '横移出料机构', station: '17–18 出料', deviceCodes: ['SORTER_002'], confidence: 'inferred', note: '按出料/分流语义关联' },
  { equipmentId: 'pump_test', modelLabel: '泵样机测试对接台', station: '20–23 功能测试', deviceCodes: ['MOTOR_001', 'MOTOR_002'], confidence: 'inferred', note: '按测试与泵机组语义关联' },
]

/** Model equipment without a defensible deviceCode association in the current contracts. */
export const UNMAPPED_MODEL_EQUIPMENT_IDS = [
  'cad_accessories', 'bli100_c40_100____', 'box030_63_b5', 'product',
  'tp80_he', '_4142626', '_4164922', '_4164923',
  'schmalz_14_05_01_00361_b95elr09jfij2v89i0ccmte0b',
  'facility', 'building', 'utilities',
] as const

/** Model facility-region IDs; these are intentionally not business devices. */
export const MODEL_FACILITY_REGION_IDS = [
  'hall_structure', 'hall_envelope', 'hall_roof', 'hall_services',
  'hall_rooms', 'hall_storage', 'hall_ground',
] as const

/** Telemetry devices that cannot be assigned one-to-one to a model Equipment_ID. */
export const UNMAPPED_DEVICE_CODES = [
  'FEEDER_002', 'MOTOR_001', 'MOTOR_002', 'PACKER_001', 'PACKER_002',
] as const

export const equipmentMappingByDeviceCode = new Map<string, ContinuousEquipmentMapping[]>()
for (const mapping of INFERRED_EQUIPMENT_DEVICE_MAPPINGS) {
  for (const code of mapping.deviceCodes) {
    equipmentMappingByDeviceCode.set(code, [...(equipmentMappingByDeviceCode.get(code) || []), mapping])
  }
}

export const continuousDeviceLabel = (deviceCode: string, fallback = '') => CONTINUOUS_DEVICE_LABELS[deviceCode] || fallback || deviceCode
