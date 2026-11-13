import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

const data = readFileSync(
  new URL('../../../models/continuous-factory-web/factory-hall-active.glb', import.meta.url),
)
const gltf = await new GLTFLoader().parseAsync(
  data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength),
  '',
)
gltf.scene.updateMatrixWorld(true)

const layers = new Map()
const fans = []
gltf.scene.traverse(node => {
  if (/^Hall_Fan_/.test(node.name)) fans.push(node)
  if (!(node instanceof THREE.Mesh) || !node.userData.Hall_Layer) return
  const layer = String(node.userData.Hall_Layer)
  const bounds = layers.get(layer) || new THREE.Box3()
  bounds.union(new THREE.Box3().setFromObject(node))
  layers.set(layer, bounds)
})

const structure = layers.get('structure')
assert.ok(structure, 'CAD factory structure must exist')
const size = structure.getSize(new THREE.Vector3())
assert.ok(size.x > 42 && size.x < 43, `CAD hall length must be about 42 m: ${size.x}`)
assert.ok(size.z > 12 && size.z < 13, `CAD hall width must be about 12 m: ${size.z}`)
assert.ok(layers.has('ground'), 'External hardstanding and floor must exist')
assert.ok(layers.has('envelope'), 'External walls, doors and windows must exist')
assert.ok(layers.has('services'), 'Ventilation and services must exist')
assert.ok(fans.length >= 4, 'Four CAD ventilation fans must exist')
assert.ok(gltf.animations.length >= 4, 'Factory ventilation must retain fan animation')
assert.ok(
  gltf.animations.some(clip => clip.tracks.some(track => track.name.startsWith('Hall_Fan_'))),
  'At least one fan animation must target a CAD Hall_Fan node',
)
const mixer = new THREE.AnimationMixer(gltf.scene)
for (const clip of gltf.animations) mixer.clipAction(clip).play()
const animatedFans = gltf.animations
  .flatMap(clip => clip.tracks)
  .map(track => THREE.PropertyBinding.findNode(gltf.scene, THREE.PropertyBinding.parseTrackName(track.name).nodeName))
  .filter(node => node instanceof THREE.Object3D)
const before = animatedFans.map(node => node.quaternion.clone())
mixer.update(.5)
assert.ok(
  animatedFans.some((node, index) => !node.quaternion.equals(before[index])),
  'CAD ventilation fans must rotate when playback is enabled',
)
mixer.stopAllAction()
mixer.uncacheRoot(gltf.scene)

console.log(
  `PASS: CAD factory environment is ${size.x.toFixed(2)} x ${size.z.toFixed(2)} m with ${fans.length} animated fans.`,
)
