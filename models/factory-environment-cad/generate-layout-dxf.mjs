import fs from 'node:fs'
import * as THREE from '../../apps/web/node_modules/three/build/three.module.js'
import { GLTFLoader } from '../../apps/web/node_modules/three/examples/jsm/loaders/GLTFLoader.js'

const folder = new URL('.', import.meta.url)
const hallPath = new URL('../continuous-factory-web/factory-hall-active.glb', import.meta.url)
const linePath = new URL('../LINE_001_demo.glb', import.meta.url)

async function load(path) {
  const data = fs.readFileSync(path)
  return new GLTFLoader().parseAsync(
    data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength),
    '',
  )
}

function layerBounds(root, layer) {
  root.updateMatrixWorld(true)
  const result = new THREE.Box3()
  root.traverse(node => {
    if (!(node instanceof THREE.Mesh) || node.userData.Hall_Layer !== layer) return
    result.union(new THREE.Box3().setFromObject(node))
  })
  return result
}

function equipmentBounds(root) {
  root.updateMatrixWorld(true)
  const result = new THREE.Box3()
  root.traverse(node => {
    if (!(node instanceof THREE.Mesh)) return
    let owner = node
    let device = false
    while (owner) {
      device ||= Boolean(owner.userData.deviceCode)
      if (owner === root) break
      owner = owner.parent
    }
    if (!device) return
    node.geometry.computeBoundingBox()
    if (node.geometry.boundingBox) {
      result.union(node.geometry.boundingBox.clone().applyMatrix4(node.matrixWorld))
    }
  })
  return result
}

const hall = await load(hallPath)
const productionLine = await load(linePath)
const structure = layerBounds(hall.scene, 'structure')
const ground = layerBounds(hall.scene, 'ground')
const structureCenter = structure.getCenter(new THREE.Vector3())
const lineBounds = equipmentBounds(productionLine.scene)
const lineSize = lineBounds.getSize(new THREE.Vector3())
const lineCenter = lineBounds.getCenter(new THREE.Vector3())
const lineScale = 12 / Math.max(lineSize.x, lineSize.y, lineSize.z)

const definitions = [
  { layer: 'E-LIGHTING', prefix: 'LED', match: /^LED灯板\d*$/, shape: 'rect' },
  { layer: 'E-EXIT', prefix: 'EXIT', match: /^应急出口灯箱\d*$/, shape: 'rect' },
  { layer: 'F-SPRINKLER', prefix: 'SPK', match: /^喷淋溅水盘\d*$/, shape: 'circle' },
  { layer: 'F-EXTINGUISHER', prefix: 'EXT', match: /^灭火器筒体\d*$/, shape: 'circle' },
  { layer: 'F-HYDRANT', prefix: 'HYD', match: /^消火栓箱体\d*$/, shape: 'rect' },
  { layer: 'F-ALARM', prefix: 'ALM', match: /^手动报警按钮\d*$/, shape: 'triangle' },
  { layer: 'F-SOUNDER', prefix: 'SND', match: /^消防警报器\d*$/, shape: 'circle' },
  { layer: 'V-FAN', prefix: 'FAN', match: /^排风机筒体\d*$/, shape: 'circle' },
]

const planItems = []
hall.scene.traverse(node => {
  if (!(node instanceof THREE.Mesh)) return
  const definition = definitions.find(item => item.match.test(node.name))
  if (!definition) return
  const bounds = new THREE.Box3().setFromObject(node)
  const center = bounds.getCenter(new THREE.Vector3())
  const size = bounds.getSize(new THREE.Vector3())
  planItems.push({
    ...definition,
    x: center.x - structureCenter.x,
    y: center.z,
    sizeX: Math.max(size.x, .18),
    sizeZ: Math.max(size.z, .18),
  })
})

for (const definition of definitions) {
  const items = planItems.filter(item => item.layer === definition.layer)
  items.sort((a, b) => a.y - b.y || a.x - b.x)
  items.forEach((item, index) => {
    item.label = `${definition.prefix}-${String(index + 1).padStart(2, '0')}`
  })
}

const pair = (code, value) => `${code}\r\n${value}\r\n`
const toDrawing = value => (value * 1000).toFixed(1)
const layers = [
  ['0', 7], ['A-GROUND', 9], ['A-STRUCTURE', 8], ['M-LINE-001', 4],
  ['E-LIGHTING', 2], ['E-EXIT', 3], ['F-SPRINKLER', 1], ['F-EXTINGUISHER', 1],
  ['F-HYDRANT', 1], ['F-ALARM', 1], ['F-SOUNDER', 1], ['V-FAN', 5], ['A-TEXT', 7],
]
const parts = [
  pair(0, 'SECTION'), pair(2, 'HEADER'),
  pair(9, '$ACADVER'), pair(1, 'AC1009'),
  pair(9, '$INSUNITS'), pair(70, 4),
  pair(9, '$MEASUREMENT'), pair(70, 1),
  pair(0, 'ENDSEC'),
  pair(0, 'SECTION'), pair(2, 'TABLES'),
  pair(0, 'TABLE'), pair(2, 'LAYER'), pair(70, layers.length),
]
for (const [name, color] of layers) {
  parts.push(pair(0, 'LAYER'), pair(2, name), pair(70, 0), pair(62, color), pair(6, 'CONTINUOUS'))
}
parts.push(pair(0, 'ENDTAB'), pair(0, 'ENDSEC'), pair(0, 'SECTION'), pair(2, 'ENTITIES'))

function line(layer, x1, y1, x2, y2) {
  parts.push(pair(0, 'LINE'), pair(8, layer), pair(10, toDrawing(x1)), pair(20, toDrawing(y1)), pair(30, 0),
    pair(11, toDrawing(x2)), pair(21, toDrawing(y2)), pair(31, 0))
}
function rect(layer, minX, minY, maxX, maxY) {
  line(layer, minX, minY, maxX, minY)
  line(layer, maxX, minY, maxX, maxY)
  line(layer, maxX, maxY, minX, maxY)
  line(layer, minX, maxY, minX, minY)
}
function circle(layer, x, y, radius) {
  parts.push(pair(0, 'CIRCLE'), pair(8, layer), pair(10, toDrawing(x)), pair(20, toDrawing(y)), pair(30, 0), pair(40, toDrawing(radius)))
}
function text(layer, x, y, value, height = .25) {
  parts.push(pair(0, 'TEXT'), pair(8, layer), pair(10, toDrawing(x)), pair(20, toDrawing(y)), pair(30, 0),
    pair(40, toDrawing(height)), pair(1, value))
}
function symbol(item) {
  const radius = Math.max(.12, Math.min(.38, Math.max(item.sizeX, item.sizeZ) / 2))
  if (item.shape === 'circle') circle(item.layer, item.x, item.y, radius)
  else if (item.shape === 'triangle') {
    line(item.layer, item.x, item.y + radius, item.x - radius, item.y - radius)
    line(item.layer, item.x - radius, item.y - radius, item.x + radius, item.y - radius)
    line(item.layer, item.x + radius, item.y - radius, item.x, item.y + radius)
  } else rect(item.layer, item.x - radius, item.y - radius, item.x + radius, item.y + radius)
  text(item.layer, item.x + radius + .08, item.y, item.label, .16)
}

rect('A-GROUND', ground.min.x - structureCenter.x, ground.min.z, ground.max.x - structureCenter.x, ground.max.z)
rect('A-STRUCTURE', structure.min.x - structureCenter.x, structure.min.z, structure.max.x - structureCenter.x, structure.max.z)
rect('M-LINE-001',
  (lineBounds.min.x - lineCenter.x) * lineScale,
  (lineBounds.min.z - lineCenter.z) * lineScale,
  (lineBounds.max.x - lineCenter.x) * lineScale,
  (lineBounds.max.z - lineCenter.z) * lineScale)

for (const item of planItems) symbol(item)

const minX = ground.min.x - structureCenter.x
const maxX = ground.max.x - structureCenter.x
const maxY = ground.max.z
text('A-TEXT', minX, maxY + 1, 'CURRENT DIGITAL TWIN ENVIRONMENT', .5)
text('A-TEXT', minX, maxY + .35, '42 x 12 m FACTORY - LIGHTING / FIRE / VENTILATION', .28)
text('A-TEXT', minX, ground.min.z - 1.1, 'UNITS: mm  |  SOURCE: 42x12 m ARCHITECTURAL DWG', .22)

const legendX = maxX + 1.5
const legendY = 5.5
const counts = Object.fromEntries(definitions.map(item => [
  item.prefix,
  planItems.filter(part => part.layer === item.layer).length,
]))
text('A-TEXT', legendX, legendY, 'LEGEND / COUNTS', .42)
const legendRows = [
  ['M-LINE-001', 'LINE_001 PRODUCTION LINE'],
  ['E-LIGHTING', `LED LAMPS: ${counts.LED}`],
  ['E-EXIT', `EXIT SIGNS: ${counts.EXIT}`],
  ['F-SPRINKLER', `SPRINKLERS: ${counts.SPK}`],
  ['F-EXTINGUISHER', `EXTINGUISHERS: ${counts.EXT}`],
  ['F-HYDRANT', `HYDRANT CABINETS: ${counts.HYD}`],
  ['F-ALARM', `MANUAL ALARMS: ${counts.ALM}`],
  ['F-SOUNDER', `ALARM SOUNDERS: ${counts.SND}`],
  ['V-FAN', `EXHAUST FANS: ${counts.FAN}`],
]
legendRows.forEach(([layer, label], index) => {
  const y = legendY - .65 - index * .48
  line(layer, legendX, y - .08, legendX + .55, y - .08)
  text('A-TEXT', legendX + .7, y - .16, label, .2)
})

parts.push(pair(0, 'ENDSEC'), pair(0, 'EOF'))
fs.writeFileSync(new URL('当前厂房_照明消防排风布置.dxf', folder), parts.join(''), { encoding: 'ascii' })
fs.writeFileSync(new URL('图纸统计.json', folder), JSON.stringify({
  drawing: '当前厂房_照明消防排风布置.dxf',
  units: 'mm',
  factoryStructureM: {
    length: Number((structure.max.x - structure.min.x).toFixed(2)),
    width: Number((structure.max.z - structure.min.z).toFixed(2)),
  },
  symbols: counts,
  note: 'Generated from the current CAD-derived web environment; schematic layout, not construction approval.',
}, null, 2), 'utf8')

console.log(`Generated DXF with ${planItems.length} lighting/fire/vent symbols.`)
