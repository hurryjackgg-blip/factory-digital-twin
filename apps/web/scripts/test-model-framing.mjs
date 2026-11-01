import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as THREE from 'three'
import ts from 'typescript'
import { parse, compileStyle } from '@vue/compiler-sfc'
import postcss from 'postcss'

// The canvas is created imperatively, so it does not receive Vue's scope ID.
// Check the compiled deep selector and layout contract, not just raw CSS text.
const component = readFileSync(new URL('../src/components/ThreeScene.vue', import.meta.url), 'utf8')
const { descriptor } = parse(component)
const compiledStyle = compileStyle({ source: descriptor.styles[0].content, filename: 'ThreeScene.vue', id: 'data-v-framing-test', scoped: true })
assert.deepEqual(compiledStyle.errors, [])
const rules = new Map()
postcss.parse(compiledStyle.code).walkRules(rule => {
  const declarations = new Map()
  rule.walkDecls(decl => declarations.set(decl.prop, decl.value))
  rules.set(rule.selector, declarations)
})
assert.equal(rules.get('.three-host[data-v-framing-test]')?.get('position'), 'relative')
const canvasStyle = rules.get('.three-host[data-v-framing-test] canvas')
assert.ok(canvasStyle, 'Runtime canvas needs a deep selector without its own scope ID')
for (const [property, value] of Object.entries({ position: 'absolute', inset: '0', display: 'block', width: '100%', height: '100%' })) {
  assert.equal(canvasStyle.get(property), value, `Canvas must keep ${property}: ${value} to avoid DPR-dependent cropping`)
}
console.log('PASS: compiled canvas CSS fills its host independently of the high-DPI drawing buffer.')

const source = readFileSync(new URL('../src/components/modelFraming.ts', import.meta.url), 'utf8')
const js = ts.transpileModule(source, { compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.ESNext } }).outputText
const moduleSource = js.replace("from 'three'", `from '${import.meta.resolve('three')}'`)
const { equipmentBounds, normalizeEquipment, fittedView } = await import(`data:text/javascript;base64,${Buffer.from(moduleSource).toString('base64')}`)

// Reconstruct the real GLB's hierarchy and primitive bounds (no image/WebGL needed).
const glb = readFileSync(new URL(process.argv[2] || '../public/models/factory_line_scene.glb', import.meta.url))
const gltf = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)).toString())
const nodes = gltf.nodes.map(node => {
  const group = new THREE.Group()
  group.name = node.name || ''
  group.userData = node.extras || {}
  if (node.matrix) new THREE.Matrix4().fromArray(node.matrix).decompose(group.position, group.quaternion, group.scale)
  if (node.translation) group.position.fromArray(node.translation)
  if (node.rotation) group.quaternion.fromArray(node.rotation)
  if (node.scale) group.scale.fromArray(node.scale)
  if (node.mesh !== undefined) {
    for (const primitive of gltf.meshes[node.mesh].primitives) {
      const accessor = gltf.accessors[primitive.attributes.POSITION]
      const min = new THREE.Vector3().fromArray(accessor.min)
      const max = new THREE.Vector3().fromArray(accessor.max)
      const size = max.clone().sub(min)
      const center = max.clone().add(min).multiplyScalar(.5)
      const geometry = new THREE.BoxGeometry(size.x, size.y, size.z)
      geometry.translate(center.x, center.y, center.z)
      group.add(new THREE.Mesh(geometry))
    }
  }
  return group
})
gltf.nodes.forEach((node, index) => (node.children || []).forEach(child => nodes[index].add(nodes[child])))
const scene = new THREE.Group()
gltf.scenes[gltf.scene || 0].nodes.forEach(index => scene.add(nodes[index]))
const before = equipmentBounds(scene)
const { root, bounds } = normalizeEquipment(scene)
const size = bounds.getSize(new THREE.Vector3())
assert.ok(Math.abs(Math.max(size.x, size.y, size.z) - 12) < .001)
assert.ok(Math.abs(bounds.min.y) < .001)
assert.ok(Math.abs(bounds.getCenter(new THREE.Vector3()).x) < .001)
assert.ok(Math.abs(bounds.getCenter(new THREE.Vector3()).z) < .001)
assert.ok(root.children.includes(scene))
for (const [direction, padding] of [[new THREE.Vector3(1,.7,1.6), 1.25], [new THREE.Vector3(0,1,.001), 1.25], [new THREE.Vector3(0,.15,1), 1.25], [new THREE.Vector3(.45,.65,1.8), 1.1]]) {
for (const aspect of [.55, 1, 1.6, 2.8]) {
  const view = fittedView(bounds, aspect, 38, direction, padding)
  const camera = new THREE.PerspectiveCamera(38, aspect, .01, 1000)
  camera.position.copy(view.position)
  camera.lookAt(view.target)
  camera.updateMatrixWorld(true)
  const center = view.target.clone().project(camera)
  assert.ok(Math.abs(center.x) < .0001 && Math.abs(center.y) < .0001)
  for (const x of [bounds.min.x, bounds.max.x]) for (const y of [bounds.min.y, bounds.max.y]) for (const z of [bounds.min.z, bounds.max.z]) {
    const projected = new THREE.Vector3(x, y, z).project(camera)
    assert.ok(Math.abs(projected.x) <= 1 / padding + .001 && Math.abs(projected.y) <= 1 / padding + .001, `Model clipped at aspect ${aspect}`)
    assert.ok(projected.z > -1 && projected.z < 1)
  }
}
}
console.log('PASS: actual GLB centered, grounded and fits portrait/square/wide viewports with margin.')
console.log('Original equipment size:', before.getSize(new THREE.Vector3()).toArray())
console.log('Display equipment size:', size.toArray())
