/**
 * Central business bridge for the continuous-factory web model.
 *
 * 设备口径以建模侧 2026-12-03 普查为准（见 E:\QQ\DEVICE_LIST_2026-12-03.md）：
 *   - 工序工位：5 道（托盘上料 → 滚筒输送 → 铣削加工 → 机械臂取放 → 视觉复核）
 *   - 业务设备（模型里有实体）：10 台
 *       FEEDER_001 上料机、CONVEYOR_001 滚筒线、CNC_001 铣削中心（遥测码 MOTOR_001）、
 *       ROBOT_001/002/003 三台六轴机械臂（遥测码 ROBOT_001）、VISION_001 视觉复核、
 *       STOPPER_001/002 气动挡停（遥测码 CONVEYOR_001）、SAFETY_001 急停与围栏
 *   - 其余遥测设备（PACKER_001、FEEDER_002、CONVEYOR_002、MOTOR_002、WEIGH_002、
 *     SORTER_002、PACKER_002）在三维场景中没有实体，页面统一标「未建模」。
 *
 * 遥测契约仍沿用 catalog/device-catalog.json 的 12 个设备码；模型节点名与业务码
 * 之间是"推断映射"，不得当成安全或控制绑定使用。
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

/** 工艺顺序（"生产工序联动"按这个排序，而不是按后端返回顺序）。 */
export const CONTINUOUS_PROCESS_ORDER = [
  'FEEDER_001', 'CONVEYOR_001', 'MOTOR_001', 'ROBOT_001', 'VISION_001', 'PACKER_001',
  'FEEDER_002', 'CONVEYOR_002', 'MOTOR_002', 'WEIGH_002', 'SORTER_002', 'PACKER_002',
] as const

/** 模型里有实体的业务设备（共 10 台；3 台机械臂共用 ROBOT_001 遥测）。 */
export const V43_MODEL_DEVICES = [
  { code: 'FEEDER_001', name: '托盘阵列上料机', root: 'GG-ASM_AF0_ASM', telemetry: 'FEEDER_001' },
  { code: 'CONVEYOR_001', name: '滚筒输送线（16 段）', root: '滚筒输送线_16段', telemetry: 'CONVEYOR_001' },
  { code: 'CNC_001', name: '立式铣削中心（主轴 + 工作台）', root: '21-000 General Assembly', telemetry: 'MOTOR_001' },
  { code: 'ROBOT_001', name: '六轴机械臂 · 上料取件（A 机）', root: '六轴机械手装配体', telemetry: 'ROBOT_001' },
  { code: 'ROBOT_002', name: '六轴机械臂 · 加工上下料（C 机）', root: '六轴机械手装配体.003', telemetry: 'ROBOT_001' },
  { code: 'ROBOT_003', name: '六轴机械臂 · 检测下线（B 机）', root: '六轴机械手装配体.001', telemetry: 'ROBOT_001' },
  { code: 'VISION_001', name: '在线视觉复核单元', root: 'AQA-021-A01-', telemetry: 'VISION_001' },
  { code: 'STOPPER_001', name: '气动拦截挡停（近端）', root: 'GATE_STOPPER', telemetry: 'CONVEYOR_001' },
  { code: 'STOPPER_002', name: '气动拦截挡停（视觉工位）', root: 'GATE_STOPPER_VIS', telemetry: 'CONVEYOR_001' },
  { code: 'SAFETY_001', name: '急停柱 + 隔离围栏', root: 'ESTOP_POST_001/002', telemetry: null },
] as const

/** 有三维实体的遥测设备码（页面用来隐藏「未建模」字样）。 */
export const MODELED_DEVICE_CODES = ['FEEDER_001', 'CONVEYOR_001', 'MOTOR_001', 'ROBOT_001', 'VISION_001'] as const

/** 三维场景中没有实体的遥测设备码（页面标灰「未建模」）。 */
export const UNMODELED_DEVICE_CODES = [
  'PACKER_001', 'FEEDER_002', 'CONVEYOR_002', 'MOTOR_002', 'WEIGH_002', 'SORTER_002', 'PACKER_002',
] as const

export const isModeledDevice = (deviceCode: string) => (MODELED_DEVICE_CODES as readonly string[]).includes(deviceCode)

export const isUnmodeledDevice = (deviceCode: string) => (UNMODELED_DEVICE_CODES as readonly string[]).includes(deviceCode)

/** New display names for telemetry devices retained under the existing contract. */
export const CONTINUOUS_DEVICE_LABELS: Record<string, string> = {
  FEEDER_001: '托盘阵列上料机',
  CONVEYOR_001: '滚筒输送线（16 段）',
  MOTOR_001: '立式铣削中心（主轴 + 工作台）',
  VISION_001: '在线视觉复核单元',
  ROBOT_001: '六轴机械臂取放单元',
  PACKER_001: '下料与横移出料（未建模）',
  FEEDER_002: '配套件上料（未建模）',
  CONVEYOR_002: '支线输送（未建模）',
  MOTOR_002: '滚筒驱动电机（未建模）',
  WEIGH_002: '在线称重复核（未建模）',
  SORTER_002: '成品分流（未建模）',
  PACKER_002: '入库与结单（未建模）',
}

/**
 * Inferred business associations to v43 model equipment. These are for labels,
 * navigation and highlighting only; they must not be treated as safety or
 * command bindings.
 */
export const INFERRED_EQUIPMENT_DEVICE_MAPPINGS: ContinuousEquipmentMapping[] = [
  { equipmentId: 'GG-ASM_AF0_ASM', modelLabel: '托盘阵列上料机', station: '01 托盘上料', deviceCodes: ['FEEDER_001'], confidence: 'inferred', note: '建模侧普查：上料机本体；此前误映射到铣削中心' },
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

/** Model equipment without a defensible deviceCode association in the current contracts. */
export const UNMAPPED_MODEL_EQUIPMENT_IDS = [
  'Valve_4', 'Service_Piston_Part__Feature044', 'Service_Piston_Part__Feature082',
  'Flow_horizontal_return_1', 'Flow_horizontal_return_2', 'Flow_horizontal_return_3',
  'Hall_Fan_排风机轮毂',
  'GS-260MS_机床', 'MACHINE_FIXTURE',
  'AIR_STATION_001', 'AIR_STATION_002', 'AIR_STATION_003',
  'ESTOP_POST_001', 'ESTOP_POST_002', '安全 · 急停隔离围栏', '安全 · 防撞柱螺栓',
  'facility', 'utilities',
] as const

/** Model facility-region IDs; these are intentionally not business devices. */
export const MODEL_FACILITY_REGION_IDS = [
  'hall_back', 'hall_end_left', 'hall_end_right', 'hall_band', 'office_block',
  'office_entrance', 'gable_left', 'gable_right', 'fascia', 'canopy', 'roof_seam',
  'roof_monitor', 'wall_light', 'downpipe', 'floor_slab', 'plinth', 'bollard',
] as const

/** Telemetry devices that cannot be assigned one-to-one to a model Equipment_ID. */
export const UNMAPPED_DEVICE_CODES = [
  'PACKER_001', 'FEEDER_002', 'CONVEYOR_002', 'MOTOR_002', 'WEIGH_002', 'SORTER_002', 'PACKER_002',
] as const

export const equipmentMappingByDeviceCode = new Map<string, ContinuousEquipmentMapping[]>()
for (const mapping of INFERRED_EQUIPMENT_DEVICE_MAPPINGS) {
  for (const code of mapping.deviceCodes) {
    equipmentMappingByDeviceCode.set(code, [...(equipmentMappingByDeviceCode.get(code) || []), mapping])
  }
}

export const continuousDeviceLabel = (deviceCode: string, fallback = '') => CONTINUOUS_DEVICE_LABELS[deviceCode] || fallback || deviceCode
