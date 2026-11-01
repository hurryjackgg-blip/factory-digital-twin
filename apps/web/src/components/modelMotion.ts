import * as THREE from 'three'

export type MotionDevice = {
  deviceCode: string
  status: string
  metrics: Record<string, unknown>
  timestamp?: string
}

// The delivered press represents the system's embossing/forming station.
export const modelDeviceCode = (code: string) => code.replace(/^PRESS_/, 'ROBOT_').replace(/^PLC_/, 'SAFETY_PLC_')

function ownerCode(node: THREE.Object3D | null): string {
  while (node) {
    if (node.userData.deviceCode) return modelDeviceCode(String(node.userData.deviceCode))
    // The complete-line export keeps demonstration parts at scene level.
    // Bind them to their station without reparenting their animated transforms.
    if (/^DEMO_feeder_/.test(node.name)) return 'FEEDER_001'
    if (/^DEMO_vision_/.test(node.name)) return 'VISION_001'
    if (/^DEMO_(checkweigh|feed|line)_part_/.test(node.name)) return 'CHECKWEIGH_001'
    if (/^DEMO_sealer_/.test(node.name)) return 'SEALER_001'
    if (/^DEMO_carton_/.test(node.name)) return 'TABLE_001'
    if (/^DEMO_(bag_|part_|eye_|guide_roll_|sleeve_|tension_arm_|vertical_)/.test(node.name)) return 'PACKER_001'
    const product = /^product_(\d+)_/.exec(node.name)
    if (product) return `CONVEYOR_${product[1]}`
    node = node.parent
  }
  return ''
}

const modulo = (value: number, period: number) => ((value % period) + period) % period
const positive = (value: unknown, fallback: number) => {
  const number = Number(value)
  return Number.isFinite(number) && number > 0 ? number : fallback
}

/** Relative visual playback rates, not a physically calibrated simulation. */
export function motionRate(device: MotionDevice | undefined, cycleRate = 1, now = Date.now()): number {
  if (!device || device.status !== 'RUNNING') return 0
  if (device.timestamp && (!Number.isFinite(Date.parse(device.timestamp)) || now - Date.parse(device.timestamp) > 8000)) return 0
  const metrics = device.metrics
  if (device.timestamp && metrics.jogRemainingMs !== undefined) {
    const remaining = Number(metrics.jogRemainingMs)
    if (!Number.isFinite(remaining) || now >= Date.parse(device.timestamp) + remaining) return 0
  }
  // A maintenance jog may bypass process interlocks, never safety interlocks.
  if (metrics.lineInterlocked === true && metrics.mode !== 'MAINTENANCE') return 0
  if (metrics.interlockActive === true || metrics.mainPower === false) return 0
  const modeRate = metrics.mode === 'MANUAL' ? .08 : metrics.mode === 'MAINTENANCE' ? .2 : 1
  const reference = { CONVEYOR: 1.55, MOTOR: 1420, FEEDER: 28 }[device.deviceCode.split('_')[0]]
  if (reference && metrics.speed !== undefined) {
    const speed = Number(metrics.speed)
    return Number.isFinite(speed) ? THREE.MathUtils.clamp(speed / reference, 0, 4) * cycleRate : 0
  }
  return modeRate * cycleRate
}

/** Split exported tracks by device so a single-device jog cannot move the line. */
export function createModelMotion(root: THREE.Object3D, clips: THREE.AnimationClip[]) {
  // New exports include the complete authored 30-second production sequence.
  // Legacy loop repairs would truncate its feeder and overwrite product paths.
  const completeLine = Boolean(root.getObjectByName('DEMO_bag_0'))
  const mixer = new THREE.AnimationMixer(root)
  const groups = new Map<string, THREE.KeyframeTrack[]>()
  for (const clip of clips) for (const track of clip.tracks) {
    const binding = THREE.PropertyBinding.parseTrackName(track.name)
    const node = THREE.PropertyBinding.findNode(root, binding.nodeName) as THREE.Object3D | null
    const code = ownerCode(node)
    if (!code) continue
    const tracks = groups.get(code) || []
    tracks.push(track)
    groups.set(code, tracks)
  }
  const duration = Math.max(0, ...clips.map(clip => clip.duration))
  const actions = new Map<string, THREE.AnimationAction>()
  for (const [code, tracks] of groups) {
    // The last exported feeder cycle leaves the held plate in a different pose.
    // Reuse its complete first pick/place cycle for a clean continuous loop.
    const feeder = !completeLine && code.startsWith('FEEDER_') && duration >= 3
    const playbackTracks = feeder ? tracks.map(track => {
      const copy = track.clone().trim(0, 3)
      if (copy.name.startsWith('lift_plate.')) {
        const size = copy.getValueSize()
        for (let i = 0; i < size; i++) copy.values[copy.values.length - size + i] = copy.values[i]
      }
      return copy
    }) : tracks
    actions.set(code, mixer.clipAction(new THREE.AnimationClip(code, feeder ? 3 : duration, playbackTracks)).play())
  }
  mixer.update(0)

  const restores: (() => void)[] = []
  const lights: { code: string; materials: THREE.MeshStandardMaterial[] }[] = []
  root.traverse(node => {
    if (!/^status_light([._]|$)/.test(node.name)) return
    const materials: THREE.MeshStandardMaterial[] = []
    node.traverse(child => {
      if (!(child instanceof THREE.Mesh)) return
      const original = child.material
      const clone = (material: THREE.Material) => {
        const copy = material.clone()
        if (copy instanceof THREE.MeshStandardMaterial) materials.push(copy)
        return copy
      }
      child.material = Array.isArray(original) ? original.map(clone) : clone(original)
      const copies = Array.isArray(child.material) ? child.material : [child.material]
      restores.push(() => { child.material = original; copies.forEach(material => material.dispose()) })
    })
    lights.push({ code: ownerCode(node), materials })
  })

  // The export has no UVs/textures on its belt. Add lightweight repeating grooves
  // to cloned resources; no external images or changes to the delivered asset.
  const belts: { code: string; texture: THREE.DataTexture; pitch: number }[] = []
  root.traverse(node => {
    if (!(node instanceof THREE.Mesh) || node.name !== 'belt') return
    const originalGeometry = node.geometry, originalMaterial = node.material
    const geometry = originalGeometry.clone()
    geometry.computeBoundingBox()
    const bounds = geometry.boundingBox!
    const length = bounds.max.x - bounds.min.x
    const width = bounds.max.z - bounds.min.z
    if (length <= 0 || width <= 0) { geometry.dispose(); return }
    const position = geometry.getAttribute('position')
    const uv = new Float32Array(position.count * 2)
    for (let i = 0; i < position.count; i++) {
      uv[i * 2] = (position.getX(i) - bounds.min.x) / length
      uv[i * 2 + 1] = (position.getZ(i) - bounds.min.z) / width
    }
    geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
    const pixels = new Uint8Array(64 * 4)
    for (let x = 0; x < 64; x++) {
      const shade = x < 3 ? 155 : x < 5 ? 220 : 255
      pixels.set([shade, shade, shade, 255], x * 4)
    }
    const texture = new THREE.DataTexture(pixels, 64, 1)
    texture.wrapS = texture.wrapT = THREE.RepeatWrapping
    texture.magFilter = texture.minFilter = THREE.LinearFilter
    texture.colorSpace = THREE.SRGBColorSpace
    const pitch = .0594 // Exported plate spacing in the model's local units.
    texture.repeat.set(length / pitch, 1)
    texture.needsUpdate = true
    const clone = (material: THREE.Material) => {
      const copy = material.clone()
      if (copy instanceof THREE.MeshStandardMaterial) { copy.map = texture; copy.needsUpdate = true }
      return copy
    }
    node.geometry = geometry
    node.material = Array.isArray(originalMaterial) ? originalMaterial.map(clone) : clone(originalMaterial)
    const copies = Array.isArray(node.material) ? node.material : [node.material]
    restores.push(() => {
      node.geometry = originalGeometry; node.material = originalMaterial
      geometry.dispose(); texture.dispose(); copies.forEach(material => material.dispose())
    })
    belts.push({ code: ownerCode(node), texture, pitch })
  })

  const conveyorTracks = completeLine ? [] : [...groups.entries()].filter(([code]) => code.startsWith('CONVEYOR_'))
  const transport = conveyorTracks.map(([code, tracks]) => {
    const track = tracks.find(track => /^product_\d+_0\.position$/.test(track.name)) as THREE.VectorKeyframeTrack | undefined
    if (!track) return undefined
    const products = tracks.filter(track => /^product_\d+_\d+\.position$/.test(track.name)).map(track =>
      THREE.PropertyBinding.findNode(root, THREE.PropertyBinding.parseTrackName(track.name).nodeName) as THREE.Object3D).filter(Boolean)
    const positions = products.map(node => node.position.x).sort((a, b) => a - b)
    const pitch = positions.length > 1 ? positions[1] - positions[0] : .0594
    // Wrap individual plates at the belt ends rather than letting the 12-second
    // clip carry them off the machine or visibly jump the entire plate train.
    const span = Math.max(pitch * products.length, pitch)
    const start = positions[0]
    const endDisplacement = track.values[track.values.length - 3] - track.values[0]
    const sample = (track as THREE.VectorKeyframeTrack & { createInterpolant(): THREE.Interpolant }).createInterpolant()
    return { code, products: products.map(node => ({ node, initialX: node.position.x })), start, span, sample, endDisplacement, last: track.values[0], travelled: 0 }
  }).filter(item => item !== undefined)

  const pulleys: { node: THREE.Object3D; code: string }[] = []
  root.traverse(node => { if (/^pulley_(drive|idle)$/.test(node.name)) pulleys.push({ node, code: ownerCode(node) }) })
  const pulleyAngles = new Map(pulleys.map(({ node }) => [node, node.rotation.z]))
  let disposed = false

  return {
    deviceCodes: [...actions.keys()],
    update(delta: number, devices: readonly MotionDevice[], connected: boolean) {
      if (disposed) return
      const byCode = new Map(devices.map(device => [device.deviceCode, device]))
      const press = byCode.get('ROBOT_001')
      const cycleRate = 3 / positive(press?.metrics.cycleTime, 3)
      const step = Number.isFinite(delta) ? THREE.MathUtils.clamp(delta, 0, .1) : 0
      const oldTimes = new Map<string, number>()
      for (const [code, action] of actions) {
        oldTimes.set(code, action.time)
        const rate = connected ? motionRate(byCode.get(code), code.startsWith('MOTOR_') ? 1 : cycleRate) : 0
        action.paused = rate === 0
        action.timeScale = rate
      }
      mixer.update(step)
      for (const belt of transport) {
        const action = actions.get(belt.code)!
        const value = belt.sample.evaluate(action.time)[0]
        const travelled = value - belt.last + (action.time < oldTimes.get(belt.code)! ? belt.endDisplacement : 0)
        belt.travelled += travelled
        belt.last = value
        for (const { node, initialX } of belt.products) node.position.x = belt.start + modulo(initialX + belt.travelled - belt.start, belt.span)
        for (const surface of belts.filter(surface => surface.code === belt.code)) surface.texture.offset.x = modulo(-belt.travelled / surface.pitch, 1)
        for (const { node, code } of pulleys) if (code === belt.code) node.rotation.z = pulleyAngles.get(node)! - belt.travelled / .025
      }
      for (const light of lights) {
        const device = byCode.get(light.code === 'PLC_001' ? 'SAFETY_PLC_001' : light.code)
        const status = connected ? device?.status : 'OFFLINE'
        const color = status === 'FAULT' || status === 'ALARM' ? '#e04b52'
          : status === 'INTERLOCK' ? '#f39c35' : status === 'RUNNING' ? '#32c78a'
          : status === 'STOPPED' ? '#d7a43a' : '#68777e'
        for (const material of light.materials) {
          material.color.set(color); material.emissive.set(color)
          material.emissiveIntensity = status === 'RUNNING' || status === 'FAULT' ? .65 : .15
        }
      }
    },
    dispose() {
      if (disposed) return
      disposed = true
      mixer.stopAllAction(); mixer.uncacheRoot(root)
      restores.reverse().forEach(restore => restore())
    },
  }
}
