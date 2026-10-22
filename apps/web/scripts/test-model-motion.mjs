import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import ts from 'typescript'

const source = readFileSync(new URL('../src/components/modelMotion.ts', import.meta.url), 'utf8')
const js = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.ESNext } }).outputText
const moduleSource = js.replace("from 'three'", `from '${import.meta.resolve('three')}'`)
const { createModelMotion, modelDeviceCode, motionRate } = await import(`data:text/javascript;base64,${Buffer.from(moduleSource).toString('base64')}`)
const data = readFileSync(new URL('../public/models/factory_line_scene.glb', import.meta.url))
const load = () => new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength), '')
const device = (deviceCode, status = 'RUNNING', metrics = {}) => ({ deviceCode, status, metrics })
const all = () => [
  device('CONVEYOR_001', 'RUNNING', { speed: 1.55 }),
  device('FEEDER_001', 'RUNNING', { speed: 28 }),
  device('MOTOR_001', 'RUNNING', { speed: 1420 }),
  device('ROBOT_001', 'RUNNING', { cycleTime: 3 }),
  device('VISION_001'),
]
const step = (motion, devices, count, connected = true) => {
  for (let i = 0; i < count; i++) motion.update(1 / 60, devices, connected)
}
const snapshot = scene => ['press_head', 'suction_head', 'lift_plate', 'shaft', 'product_001_0', 'pulley_drive'].map(name => {
  const node = scene.getObjectByName(name)
  return [...node.position.toArray(), ...node.quaternion.toArray()]
})
const asset = await load()
const belt = asset.scene.getObjectByName('belt')
const originalGeometry = belt.geometry, originalMaterial = belt.material
const displayRoot = new THREE.Group()
displayRoot.add(asset.scene)
displayRoot.scale.setScalar(12 / 2.272)
displayRoot.position.set(0, 0, 0)
const motion = createModelMotion(displayRoot, asset.animations)
assert.deepEqual(new Set(motion.deviceCodes), new Set(['CONVEYOR_001', 'FEEDER_001', 'MOTOR_001', 'ROBOT_001', 'VISION_001']))
assert.equal(modelDeviceCode('PRESS_001'), 'ROBOT_001')
assert.ok(belt.geometry.getAttribute('uv'))
assert.ok(belt.material.map instanceof THREE.DataTexture)
assert.notEqual(belt.material, originalMaterial)
const before = snapshot(asset.scene)
step(motion, all(), 122)
const moving = snapshot(asset.scene)
assert.ok(moving[0][1] < before[0][1] - .005, `Exported press must move down: ${before[0][1]} -> ${moving[0][1]}`)
assert.notDeepEqual(moving[1], before[1], 'Suction feeder must pick and place')
assert.notDeepEqual(moving[3], before[3], 'Motor shaft must rotate using its exported axis')
assert.notDeepEqual(moving[4], before[4], 'Products must advance')
assert.notDeepEqual(moving[5], before[5], 'Conveyor pulley must rotate')
assert.ok(belt.material.map.offset.x > 0, 'Belt surface must move')
for (const status of ['STOPPED', 'FAULT', 'INTERLOCK', 'OFFLINE']) {
  const frozen = snapshot(asset.scene), offset = belt.material.map.offset.x
  step(motion, all().map(item => ({ ...item, status })), 60)
  assert.deepEqual(snapshot(asset.scene), frozen, `${status} must preserve the pose`)
  assert.equal(belt.material.map.offset.x, offset)
}
const frozen = snapshot(asset.scene)
step(motion, all(), 60, false)
assert.deepEqual(snapshot(asset.scene), frozen, 'Disconnected data must not keep animating')
step(motion, [], 60)
assert.deepEqual(snapshot(asset.scene), frozen, 'Missing telemetry must not animate')
step(motion, all(), 10)
assert.notDeepEqual(snapshot(asset.scene), frozen, 'Resume must continue from the paused pose')

const jogAsset = await load(), jog = createModelMotion(jogAsset.scene, jogAsset.animations)
const jogBefore = snapshot(jogAsset.scene)
step(jog, [device('FEEDER_001', 'RUNNING', { speed: 5.6, mode: 'MAINTENANCE' })], 180)
const jogAfter = snapshot(jogAsset.scene)
assert.notDeepEqual(jogAfter[1], jogBefore[1], 'Jogged feeder must move')
for (const index of [0, 3, 4, 5]) assert.deepEqual(jogAfter[index], jogBefore[index], 'Other devices must not follow a single-device jog')
const feederCycle = await load(), feederMotion = createModelMotion(feederCycle.scene, feederCycle.animations)
const feeder = [device('FEEDER_001', 'RUNNING', { speed: 28 })]
step(feederMotion, feeder, 60)
const firstCyclePose = ['suction_head', 'carry_001'].map(name => feederCycle.scene.getObjectByName(name).position.toArray())
step(feederMotion, feeder, 180 * 4)
const repeatedPose = ['suction_head', 'carry_001'].map(name => feederCycle.scene.getObjectByName(name).position.toArray())
for (let i = 0; i < firstCyclePose.length; i++) for (let j = 0; j < 3; j++) {
  assert.ok(Math.abs(firstCyclePose[i][j] - repeatedPose[i][j]) < .00001, 'Feeder must repeat a complete pick/place cycle')
}
feederMotion.dispose()

assert.equal(motionRate(device('CONVEYOR_001', 'RUNNING', { speed: 0 })), 0)
assert.equal(motionRate(device('MOTOR_001', 'RUNNING', { speed: 113.6, mode: 'MANUAL' })), .08)
assert.ok(Math.abs(motionRate(device('FEEDER_001', 'RUNNING', { speed: 5.6, mode: 'MAINTENANCE' })) - .2) < 1e-10)
assert.equal(motionRate(device('ROBOT_001', 'RUNNING', { mode: 'MANUAL' })), .08)
assert.equal(motionRate(device('ROBOT_001', 'RUNNING', { lineInterlocked: true })), 0)
assert.equal(motionRate(device('ROBOT_001', 'RUNNING', { mode: 'MAINTENANCE', lineInterlocked: true })), .2)
assert.equal(motionRate(device('ROBOT_001', 'RUNNING', { mode: 'MAINTENANCE', interlockActive: true })), 0)
assert.equal(motionRate({ ...device('ROBOT_001'), timestamp: new Date(Date.now() - 9000).toISOString() }), 0)
assert.equal(motionRate({ ...device('ROBOT_001', 'RUNNING', { jogRemainingMs: 100 }), timestamp: new Date(Date.now() - 200).toISOString() }), 0)

// Verify speed and cycle-time scaling using the actual imported tracks.
const progress = async (speed, cycleTime) => {
  const asset = await load(), motion = createModelMotion(asset.scene, asset.animations)
  const devices = [device('CONVEYOR_001', 'RUNNING', { speed }), device('ROBOT_001', 'STOPPED', { cycleTime })]
  step(motion, devices, 30) // Skip the export's first key at 1/24 second.
  const initial = asset.scene.getObjectByName('product_001_0').position.x
  step(motion, devices, 30)
  const distance = asset.scene.getObjectByName('product_001_0').position.x - initial
  motion.dispose()
  return distance
}
const normal = await progress(1.55, 3)
assert.ok(Math.abs(await progress(.775, 3) / normal - .5) < .03)
assert.ok(Math.abs(await progress(1.55, 6) / normal - .5) < .03)

// Run past multiple 12-second clip boundaries: no plate may leave the belt,
// and only plates at an endpoint may wrap (not the complete train at once).
const loopAsset = await load(), loop = createModelMotion(loopAsset.scene, loopAsset.animations)
const products = []
loopAsset.scene.traverse(node => { if (/^product_001_\d+$/.test(node.name)) products.push(node) })
const start = Math.min(...products.map(node => node.position.x))
const end = start + .0594 * products.length
for (let i = 0; i < 60 * 38; i++) {
  const positions = products.map(node => node.position.x)
  loop.update(1 / 60, all(), true)
  let wraps = 0
  for (let j = 0; j < products.length; j++) {
    assert.ok(products[j].position.x >= start - .0001 && products[j].position.x < end + .0001)
    const change = products[j].position.x - positions[j]
    if (change < -.1) wraps++
    else assert.ok(Math.abs(change) < .01, 'Clip boundary must not jump all plates backwards')
  }
  assert.ok(wraps <= 1)
}

const light = asset.scene.getObjectByName('status_light')
let lightMaterial
light.traverse(node => { if (node instanceof THREE.Mesh) lightMaterial = node.material })
motion.update(0, [device('CONVEYOR_001', 'FAULT')], true)
assert.equal(lightMaterial.color.getHexString(), 'e04b52')
motion.update(0, all(), false)
assert.equal(lightMaterial.color.getHexString(), '68777e')
motion.dispose(); motion.dispose(); jog.dispose(); loop.dispose()
assert.equal(belt.geometry, originalGeometry)
assert.equal(belt.material, originalMaterial)
console.log('PASS: real GLB motion, per-device jog, pause/resume, speed/cycle scaling, disconnect/stale safety, belt surface, loop continuity, lights and cleanup.')
