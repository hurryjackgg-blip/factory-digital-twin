import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import ts from 'typescript'

const source = readFileSync(new URL('../src/components/modelMotion.ts', import.meta.url), 'utf8')
const js = ts.transpileModule(source, {
  compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.ESNext },
}).outputText
const moduleSource = js.replace("from 'three'", `from '${import.meta.resolve('three')}'`)
const { createModelMotion } = await import(
  `data:text/javascript;base64,${Buffer.from(moduleSource).toString('base64')}`
)

const data = readFileSync(new URL('../public/models/factory_line_scene.glb', import.meta.url))
const asset = await new GLTFLoader().parseAsync(
  data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength),
  '',
)
const motion = createModelMotion(asset.scene, asset.animations)
const devices = ['CONVEYOR_001', 'FEEDER_001', 'MOTOR_001', 'ROBOT_001', 'VISION_001'].map(
  deviceCode => ({ deviceCode, status: 'RUNNING', metrics: {} }),
)
const names = ['product_001_0', 'suction_head', 'carry_001', 'press_head']
const ranges = Object.fromEntries(
  names.map(name => [name, { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity }]),
)

for (let frame = 0; frame <= 12 * 60; frame++) {
  motion.update(1 / 60, devices, true)
  for (const name of names) {
    const node = asset.scene.getObjectByName(name)
    assert.ok(node, `${name} must exist`)
    const range = ranges[name]
    range.minX = Math.min(range.minX, node.position.x)
    range.maxX = Math.max(range.maxX, node.position.x)
    range.minY = Math.min(range.minY, node.position.y)
    range.maxY = Math.max(range.maxY, node.position.y)
  }
}

assert.ok(ranges.product_001_0.maxY - ranges.product_001_0.minY < 1e-6, 'Product must stay on the belt')
assert.ok(ranges.product_001_0.maxX - ranges.product_001_0.minX > 0.05, 'Product must move along the belt')
assert.ok(ranges.suction_head.maxY - ranges.suction_head.minY > 0.05, 'Suction head must move vertically')
assert.ok(ranges.carry_001.maxY - ranges.carry_001.minY > 0.05, 'Carry gripper must move vertically')
assert.ok(ranges.press_head.maxY - ranges.press_head.minY > 0.02, 'Press head must move vertically')

console.log('PASS: products stay on the belt while the feeder gripper moves vertically.')
