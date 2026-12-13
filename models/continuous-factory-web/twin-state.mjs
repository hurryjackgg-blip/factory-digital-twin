/**
 * 三维侧的实时状态推导（纯逻辑，可在 node 里测试）。
 *
 * 输入父页面推送的 TwinSnapshot，输出"每个工位/分组该显示什么颜色、什么文字"。
 * 不依赖 three.js，不产生任何数据；所有状态都来自快照。
 */
export const TWIN_STALE_MS = 8000

export const STATUS_LABELS = {
  RUNNING: '运行中',
  STOPPED: '已停止',
  FAULT: '故障',
  ALARM: '异常报警',
  INTERLOCK: '联锁动作',
  MAINTENANCE: '维护中',
  OFFLINE: '离线',
}

export const STATUS_COLORS = {
  RUNNING: '#32c78a',
  STOPPED: '#d7a43a',
  FAULT: '#e04b52',
  ALARM: '#e04b52',
  INTERLOCK: '#f39c35',
  MAINTENANCE: '#4aa3df',
  OFFLINE: '#68777e',
}

export function statusLabel(status) {
  return STATUS_LABELS[status] || STATUS_LABELS.OFFLINE
}

export function statusColor(status, stale = false) {
  if (stale) return STATUS_COLORS.OFFLINE
  return STATUS_COLORS[status] || STATUS_COLORS.OFFLINE
}

/** 快照是否已失效（父页面断连 / 快照太旧）。 */
export function isSnapshotStale(snapshot, now = Date.now()) {
  if (!snapshot) return true
  if (!snapshot.connected) return true
  if (!snapshot.ts || now - snapshot.ts > TWIN_STALE_MS) return true
  return false
}

/**
 * 三维页当前应该处于哪种模式：
 *   live    —— 收到有效快照，按真实数据展示
 *   demo    —— 没有快照 / 强制演示，保持模型动画
 *   offline —— 曾收到过快照但已断连或超时，明确显示离线
 */
export function resolveTwinMode(snapshot, now = Date.now(), forced = null) {
  if (forced === 'demo') return 'demo'
  if (!snapshot) return 'demo'
  if (isSnapshotStale(snapshot, now)) return 'offline'
  return 'live'
}

/** 线体是否在运行（只有真实 RUNNING 且快照有效才算）。 */
export function isLineRunning(snapshot, now = Date.now()) {
  if (resolveTwinMode(snapshot, now) !== 'live') return false
  return snapshot.lineStatus === 'RUNNING'
}

export function productionClock(snapshot, now = Date.now()) {
  const conveyor = snapshot?.devices?.find(device => device.code === 'CONVEYOR_001');
  if (!conveyor || conveyor.stale || isSnapshotStale(snapshot, now) ||
      conveyor.status === 'OFFLINE' || !conveyor.ts || now - conveyor.ts > TWIN_STALE_MS) return null;

  const seconds = conveyor.metrics?.runSeconds;
  const status = ['FAULT', 'INTERLOCK'].includes(snapshot.lineStatus) ? snapshot.lineStatus : conveyor.status;
  const automatic = (conveyor.metrics?.mode ?? 'AUTO') === 'AUTO';
  const running = status === 'RUNNING' && automatic;
  return {
    status,
    automatic,
    running,
    seconds: Number.isFinite(seconds) && seconds >= 0
      ? seconds + (running ? Math.max(0, now - conveyor.ts) / 1000 : 0)
      : null,
  };
}

/** 遥测码 → 三维工位分组的固定映射（与 v43.js 的 stations 键对应）。 */
export const TELEMETRY_GROUPS = {
  feeder: ['FEEDER_001', 'ROBOT_001'],
  conveyor: ['CONVEYOR_001'],
  machining: ['MOTOR_001', 'ROBOT_001'],
  inspection: ['VISION_001', 'ROBOT_001'],
}

/** 工位中文名（状态牌主标题）。 */
export const STATION_NAMES = {
  feeder: '上料工位',
  conveyor: '输送线',
  machining: '铣削加工',
  inspection: '视觉检测',
}

/** 有三维实体的遥测设备码（其余设备只在 HUD 列表里标"无三维实体"）。 */
export const MODELED_TELEMETRY_CODES = [...new Set(Object.values(TELEMETRY_GROUPS).flat())]

export function isModeledTelemetry(code) {
  return MODELED_TELEMETRY_CODES.includes(code)
}

/** 逐设备状态（状态牌用）：遥测码 → 颜色/文案，全部来自快照。 */
export function deviceStates(snapshot) {
  const result = {}
  if (!snapshot) return result
  for (const device of snapshot.devices || []) {
    result[device.code] = {
      code: device.code,
      name: device.name || device.code,
      status: device.status,
      stale: Boolean(device.stale),
      color: statusColor(device.status, device.stale),
      label: device.stale ? '遥测超时' : statusLabel(device.status),
    }
  }
  return result
}

/**
 * 遥测码 → 三维工位分组。一个遥测码可以对应多个工位
 * （例如 ROBOT_001 同时代表上料、加工、检测三台机械臂）。
 */
export function groupStates(snapshot, telemetryGroups) {
  const result = {}
  if (!snapshot || !telemetryGroups) return result
  const byCode = new Map()
  for (const device of snapshot.devices || []) byCode.set(device.code, device)
  for (const [groupId, codes] of Object.entries(telemetryGroups)) {
    const list = Array.isArray(codes) ? codes : [codes]
    const devices = list.map(code => byCode.get(code)).filter(Boolean)
    if (!devices.length) continue
    // 多台设备共用一个工位时，取"最严重"的状态展示：故障 > 联锁 > 停止 > 运行。
    const priority = ['FAULT', 'ALARM', 'INTERLOCK', 'STOPPED', 'MAINTENANCE', 'RUNNING', 'OFFLINE']
    const primary = [...devices].sort((left, right) => priority.indexOf(left.status) - priority.indexOf(right.status))[0]
    result[groupId] = {
      code: primary.code,
      name: STATION_NAMES[groupId] || groupId,
      deviceName: primary.name || primary.code,
      status: primary.status,
      stale: Boolean(primary.stale),
      color: statusColor(primary.status, primary.stale),
      label: primary.stale ? '遥测超时' : statusLabel(primary.status),
      codes: devices.map(device => device.code),
    }
  }
  return result
}

/** 动画倍速：只有运行中才按真实速度缩放，范围 0.2~3。 */
export function animationSpeedFactor(snapshot, referenceSpeed = 1.6, now = Date.now()) {
  if (!snapshot || !isLineRunning(snapshot, now)) return 0
  const conveyor = (snapshot.devices || []).find(device => device.code === 'CONVEYOR_001')
  const speed = Number(conveyor?.metrics?.speed)
  if (!Number.isFinite(speed) || speed <= 0) return 1
  return Math.min(3, Math.max(0.2, speed / referenceSpeed))
}

/** 给 HUD 用的行数据（只展示后端真实值，没有就显示 —）。 */
export function hudRows(snapshot) {
  if (!snapshot) return []
  return (snapshot.devices || []).map(device => ({
    code: device.code,
    name: device.name || device.code,
    status: device.status,
    modeled: isModeledTelemetry(device.code),
    label: device.stale ? '遥测超时' : statusLabel(device.status),
    color: statusColor(device.status, device.stale),
    productCount: Number.isFinite(Number(device.metrics?.productCount)) ? Number(device.metrics.productCount) : null,
    speed: Number.isFinite(Number(device.metrics?.speed)) ? Number(device.metrics.speed) : null,
    temperature: Number.isFinite(Number(device.metrics?.temperature)) ? Number(device.metrics.temperature) : null,
    updatedAt: device.ts ? new Date(device.ts).toLocaleTimeString('zh-CN', { hour12: false }) : '--',
  }))
}
