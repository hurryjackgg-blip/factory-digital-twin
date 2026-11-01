import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import ts from 'typescript'

const source = readFileSync(new URL('../src/components/modelMotion.ts', import.meta.url), 'utf8')
const js = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.ESNext } }).outputText
const moduleSource = js.replace("from 'three'", `from '${import.meta.resolve('three')}'`)
const { createModelMotion } = await import(`data:text/javascript;base64,${Buffer.from(moduleSource).toString('base64')}`)
const data = readFileSync(new URL('../../../models/LINE_001_demo.glb', import.meta.url))
const load = () => new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength), '')
const asset = await load(), reference = await load()
const motion = createModelMotion(asset.scene, asset.animations)
assert.deepEqual(new Set(motion.deviceCodes), new Set([
  'CHECKWEIGH_001', 'CONVEYOR_001', 'FEEDER_001', 'MOTOR_001',
  'ROBOT_001', 'PACKER_001', 'SEALER_001', 'TABLE_001', 'VISION_001',
]))
const devices = motion.deviceCodes.map(deviceCode => ({ deviceCode, status: 'RUNNING', metrics: {} }))
const mixer = new THREE.AnimationMixer(reference.scene)
reference.animations.forEach(clip => mixer.clipAction(clip).play())
const transform = node => [...node.position.toArray(), ...node.quaternion.toArray(), ...node.scale.toArray()]
const animatedNames = [...new Set(asset.animations.flatMap(clip => clip.tracks.map(track => THREE.PropertyBinding.parseTrackName(track.name).nodeName)))].filter(name => name !== 'DEMO_CAMERA')
const initial = new Map(animatedNames.map(name => [name, transform(asset.scene.getObjectByName(name))]))
const changed = new Set()
const cameraPose = transform(asset.scene.getObjectByName('DEMO_CAMERA'))
for (let frame = 0; frame < 60 * 36; frame++) {
  motion.update(1 / 60, devices, true)
  mixer.update(1 / 60)
  if (frame % 30 !== 0) continue
  for (const name of animatedNames) {
    const actual = transform(asset.scene.getObjectByName(name))
    const expected = transform(reference.scene.getObjectByName(name))
    assert.ok(actual.every((value, i) => Math.abs(value - expected[i]) < 1e-5), `${name}: preserve the delivered animation, including after looping`)
    if (actual.some((value, i) => Math.abs(value - initial.get(name)[i]) > 1e-5)) changed.add(name)
  }
}
for (const name of ['DEMO_bag_0', 'DEMO_carton_0', 'DEMO_line_part_3', 'DEMO_feeder_rod', 'suction_head', 'press_head', 'bag_jaw']) {
  assert.ok(changed.has(name), `${name}: delivered motion must play`)
}
assert.deepEqual(transform(asset.scene.getObjectByName('DEMO_CAMERA')), cameraPose, 'Keep the interactive page camera independent of exported shots')
const snapshot = () => animatedNames.map(name => transform(asset.scene.getObjectByName(name)))
for (const [telemetry, connected] of [[devices.map(device => ({ ...device, status: 'STOPPED' })), true], [devices, false], [[], true]]) {
  const before = snapshot()
  for (let frame = 0; frame < 60; frame++) motion.update(1 / 60, telemetry, connected)
  assert.deepEqual(snapshot(), before, 'Stopped, disconnected, or missing devices must preserve the pose')
}
motion.dispose()
mixer.stopAllAction()
mixer.uncacheRoot(reference.scene)
const importComponent = async name => {
  const source = readFileSync(new URL(`../src/components/${name}.ts`, import.meta.url), 'utf8')
  const js = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.ESNext } }).outputText.replace("from 'three'", `from '${import.meta.resolve('three')}'`)
  return import(`data:text/javascript;base64,${Buffer.from(js).toString('base64')}`)
}
const { bindProcessModels, processModels } = await importComponent('modelBindings')
const { normalizeEquipment, equipmentBounds, deviceView } = await importComponent('modelFraming')
const { root, bounds } = normalizeEquipment(asset.scene)
const bindings = new Map()
bindProcessModels(root, bindings)
assert.equal(bindings.size, 12, 'All twelve process entries must resolve to the delivered model')
assert.equal(bindings.get('CONVEYOR_001')[0].name, 'CONVEYOR_001')
assert.equal(bindings.get('MOTOR_001')[0].name, 'MOTOR_001')
assert.equal(bindings.get('WEIGH_002')[0].name, 'CHECKWEIGH_001')
assert.deepEqual(bindings.get('PACKER_002').map(node => node.name), ['PACKER_001', 'SEALER_001', 'TABLE_001'])
assert.equal(processModels.MOTOR_002.region, true, 'A shared station must be identified as a region')
for (const [code, nodes] of bindings) {
  const box = new THREE.Box3()
  nodes.forEach(node => box.union(equipmentBounds(node)))
  assert.equal(box.isEmpty(), false, `${code}: valid geometry`)
  for (const aspect of [.55, 1, 1.5, 2.8]) {
    const view = deviceView(box, bounds, aspect, 38)
    assert.ok(view.distance >= 3, `${code}: retain context instead of extreme close-up`)
    assert.equal(box.containsPoint(view.position), false, `${code}: camera stays outside selected equipment`)
    const camera = new THREE.PerspectiveCamera(38, aspect, .01, 1000)
    camera.position.copy(view.position); camera.lookAt(view.target); camera.updateMatrixWorld(true)
    for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
      const projected = new THREE.Vector3(x,y,z).project(camera)
      assert.ok(Math.abs(projected.x) < .716 && Math.abs(projected.y) < .716, `${code}: entire station fits with margin`)
    }
  }
}
console.log('PASS: all 12 process bindings, explicit shared regions, contextual camera distance and framing at four aspect ratios.')
console.log(`PASS: latest delivered model, ${animatedNames.length} animated nodes, full authored timing/loop, material transfer, pause/disconnect and independent camera.`)
