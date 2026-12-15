// Split glTF animations out of a GLB into a standalone JSON (animation script data).
// Usage: node split_glb_animations.mjs <in.glb> <out.json>
import { open, writeFile } from 'node:fs/promises'

const [inPath, outPath] = process.argv.slice(2)
const f = await open(inPath, 'r')

const head = Buffer.alloc(20)
await f.read(head, 0, 20, 0)
const jsonLen = head.readUInt32LE(12)
const jsonBuf = Buffer.alloc(jsonLen)
await f.read(jsonBuf, 0, jsonLen, 20)
const gltf = JSON.parse(jsonBuf.toString('utf8'))

const binHead = Buffer.alloc(8)
await f.read(binHead, 0, 8, 20 + jsonLen)
const binLen = binHead.readUInt32LE(0)
const bin = Buffer.alloc(binLen)
await f.read(bin, 0, binLen, 28 + jsonLen)
await f.close()

const CT = { 5120: [Int8Array, 1], 5121: [Uint8Array, 1], 5122: [Int16Array, 2], 5123: [Uint16Array, 2], 5125: [Uint32Array, 4], 5126: [Float32Array, 4] }
const NC = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 }

function readAccessor(i) {
  const a = gltf.accessors[i]
  const bv = gltf.bufferViews[a.bufferView]
  const [Arr, sz] = CT[a.componentType]
  const n = NC[a.type]
  const stride = bv.byteStride || n * sz
  const base = (bv.byteOffset || 0) + (a.byteOffset || 0)
  const out = []
  for (let k = 0; k < a.count; k++) {
    const row = []
    for (let c = 0; c < n; c++) row.push(new Arr(bin.buffer, bin.byteOffset + base + k * stride + c * sz, 1)[0])
    out.push(n === 1 ? row[0] : row)
  }
  return out
}

const clips = []
for (const anim of gltf.animations || []) {
  let duration = 0
  const tracks = []
  for (const ch of anim.channels) {
    const s = anim.samplers[ch.sampler]
    const times = readAccessor(s.input)
    const values = readAccessor(s.output)
    const tLast = times.length ? times[times.length - 1] : 0
    if (tLast > duration) duration = tLast
    tracks.push({
      node: gltf.nodes[ch.target.node]?.name ?? '?',
      path: ch.target.path,
      interpolation: s.interpolation || 'LINEAR',
      times,
      values,
    })
  }
  clips.push({ name: anim.name, duration: +duration.toFixed(4), tracks })
}

const out = {
  source: inPath.split(/[\\/]/).pop(),
  clipCount: clips.length,
  nodeCount: (gltf.nodes || []).length,
  clips,
}
await writeFile(outPath, JSON.stringify(out))
console.log(JSON.stringify({ clips: clips.length, tracks: clips.reduce((s, c) => s + c.tracks.length, 0), bytes: JSON.stringify(out).length }))
