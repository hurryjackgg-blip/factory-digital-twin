import * as THREE from 'three'

export type MotionDevice = { deviceCode: string; deviceName?: string; status: string; metrics: Record<string, any> }
type MotionAction = { action: THREE.AnimationAction; deviceCode?: string }

/**
 * 模型资产码 → 遥测设备码。权威定义见 `catalog/model-mapping.json`，
 * `tools/check_device_contract.py` 会校验两处一致。
 */
const MODEL_DEVICE_ALIASES: Record<string, string> = {
  PRESS_001: 'ROBOT_001',
  PLC_001: 'SAFETY_PLC_001',
}

/** 动画轨道没有独立 deviceCode 时，按节点名归到对应设备（物料随输送机移动）。 */
const MODEL_TRACK_ALIASES: { pattern: RegExp; deviceCode: string }[] = [
  { pattern: /^product_001_\d+$/, deviceCode: 'CONVEYOR_001' },
]

const TELEMETRY_TO_MODEL: Record<string, string> = Object.fromEntries(
  Object.entries(MODEL_DEVICE_ALIASES).map(([modelCode, deviceCode]) => [deviceCode, modelCode]),
)

/** GLB extras use model asset codes; keep them aligned with telemetry device codes. */
export function modelDeviceCode(value: string) {
  const code = value.trim()
  return MODEL_DEVICE_ALIASES[code] || code
}

/** 遥测设备码对应的模型资产码；没有别名时返回自身，用于页面标注“模型资产”。 */
export function modelAssetCode(deviceCode: string) {
  return TELEMETRY_TO_MODEL[deviceCode] || deviceCode
}

function relativeSpeed(device: MotionDevice | undefined) {
  if (!device || device.status !== 'RUNNING') return 0
  const type = device.deviceCode.split('_')[0]
  const metrics = device.metrics || {}
  let ratio = 1
  if (type === 'CONVEYOR') ratio = Number(metrics.speed || 0) / 1.7
  else if (type === 'FEEDER') ratio = Number(metrics.speed || 0) / 30
  else if (type === 'MOTOR') ratio = Number(metrics.speed || 0) / 1450
  else if (type === 'ROBOT') ratio = 4 / Math.max(Number(metrics.cycleTime || 4), .1)
  else if (type === 'VISION') ratio = Number(metrics.passRate || 99) / 99
  return Number.isFinite(ratio) ? Math.min(1.8, Math.max(.2, ratio)) : 1
}

/**
 * Split the delivered 30-track animation into per-device clips. Each device is then
 * played, paused or slowed according to its own live telemetry instead of one global loop.
 */
export function createModelMotion(root: THREE.Object3D, clips: THREE.AnimationClip[]) {
  const mixer = new THREE.AnimationMixer(root)
  const actions: MotionAction[] = []
  const codeByNodeName = new Map<string, string>()

  root.traverse(node => {
    const code = String(node.userData?.deviceCode || '')
    if (code) codeByNodeName.set(node.name, modelDeviceCode(code))
  })

  for (const clip of clips) {
    const groups = new Map<string, THREE.KeyframeTrack[]>()
    for (const track of clip.tracks) {
      const parsed = THREE.PropertyBinding.parseTrackName(track.name)
      const trackCode = MODEL_TRACK_ALIASES.find(rule => rule.pattern.test(parsed.nodeName))?.deviceCode
      const code = codeByNodeName.get(parsed.nodeName) || trackCode || '__line'
      const list = groups.get(code) || []
      list.push(track)
      groups.set(code, list)
    }
    for (const [key, tracks] of groups) {
      if (!tracks.length) continue
      const action = mixer.clipAction(new THREE.AnimationClip(`${clip.name}:${key}`, clip.duration, tracks))
      action.play()
      action.timeScale = 0
      actions.push({ action, deviceCode: key === '__line' ? undefined : key })
    }
  }

  return {
    update(delta: number, devices: MotionDevice[] = [], connected = false) {
      const byCode = new Map(devices.map(device => [device.deviceCode, device]))
      const lineRunning = connected && devices.some(device => device.status === 'RUNNING')
      for (const entry of actions) {
        const scale = !connected ? 0 : entry.deviceCode ? relativeSpeed(byCode.get(entry.deviceCode)) : (lineRunning ? 1 : 0)
        entry.action.timeScale = scale
      }
      mixer.update(delta)
    },
    dispose() {
      mixer.stopAllAction()
      mixer.uncacheRoot(root)
    },
  }
}
