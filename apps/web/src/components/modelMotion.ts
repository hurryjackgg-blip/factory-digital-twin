import * as THREE from 'three'

export type MotionDevice = { deviceCode: string; status: string; metrics: Record<string, any> }
type MotionAction = { action: THREE.AnimationAction; deviceCode?: string }

const MODEL_DEVICE_ALIASES: Record<string, string> = {
  PRESS_001: 'ROBOT_001',
  PLC_001: 'SAFETY_PLC_001',
}

/** GLB extras use model asset codes; keep them aligned with telemetry device codes. */
export function modelDeviceCode(value: string) {
  const code = value.trim()
  return MODEL_DEVICE_ALIASES[code] || code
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
  const nodesByName = new Map<string, THREE.Object3D>()
  const lockedY: Array<{ node: THREE.Object3D; y: number }> = []
  const FLOATING_ALLOWED = new Set(['press_head', 'lift_plate', 'suction_head', 'carry_001'])

  root.traverse(node => {
    const code = String(node.userData?.deviceCode || '')
    nodesByName.set(node.name, node)
    if (code) codeByNodeName.set(node.name, modelDeviceCode(code))
  })

  for (const clip of clips) {
    const groups = new Map<string, THREE.KeyframeTrack[]>()
    for (const track of clip.tracks) {
      const parsed = THREE.PropertyBinding.parseTrackName(track.name)
      // 交付模型里 product_* / ejector 的平移轨道会把物料抬离产线。这里只锁住物料和
      // 顶出机构的 Y；夹子、压印头和升降板的上下动作必须保留。
      if (parsed.propertyName === 'position' && !FLOATING_ALLOWED.has(parsed.nodeName)
          && !lockedY.some(item => item.node === nodesByName.get(parsed.nodeName))) {
        const node = nodesByName.get(parsed.nodeName)
        if (node) lockedY.push({ node, y: node.position.y })
      }
      const code = codeByNodeName.get(parsed.nodeName) || '__line'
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
      for (const item of lockedY) item.node.position.y = item.y
    },
    dispose() {
      mixer.stopAllAction()
      mixer.uncacheRoot(root)
    },
  }
}
