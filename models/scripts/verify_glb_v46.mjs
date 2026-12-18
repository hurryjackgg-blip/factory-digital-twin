// verify_glb_v46.mjs — read-only GLB JSON-chunk stats for the v46 delivery check.
// usage: node verify_glb_v46.mjs <path-to.glb>
// prints one JSON object on stdout; exit 1 when the file is not a readable GLB.
import fs from 'node:fs';

const p = process.argv[2];
if (!p) { console.error('usage: node verify_glb_v46.mjs <glb>'); process.exit(2); }
const buf = fs.readFileSync(p);
if (buf.length < 20 || buf.readUInt32LE(0) !== 0x46546c67) { console.error('not a GLB'); process.exit(1); }
const chunkLen = buf.readUInt32LE(12);
if (buf.readUInt32LE(16) !== 0x4e4f534a) { console.error('first chunk is not JSON'); process.exit(1); }
const json = JSON.parse(buf.slice(20, 20 + chunkLen).toString('utf8'));

const acc = json.accessors || [];
let tris = 0, prims = 0;
for (const m of (json.meshes || [])) for (const pr of (m.primitives || [])) {
  prims++;
  if (pr.indices !== undefined) tris += acc[pr.indices].count / 3;
  else if (pr.attributes && pr.attributes.POSITION !== undefined) tris += acc[pr.attributes.POSITION].count / 3;
}
const mats = json.materials || [];
let textured = 0, noColor = 0;
for (const m of mats) {
  const pm = m.pbrMetallicRoughness || {};
  if (pm.baseColorTexture !== undefined) textured++;
  else if (pm.baseColorFactor === undefined) noColor++;
}
const names = new Set((json.nodes || []).map(n => n.name || ''));
const anims = (json.animations || []).map(a => a.name || '');
const nodeNames = (json.nodes || []).map(n => n.name || '');
const hasChannel = (clipName, nodeName, path) => (json.animations || []).some(a => a.name === clipName &&
  a.channels.some(ch => nodeNames[ch.target.node] === nodeName && ch.target.path === path));
const hasCncMotionClips = hasChannel('21-300 Spindle Assembly动作', '21-300 Spindle Assembly', 'translation') &&
  hasChannel('21-410-001 Table动作', '21-410-001 Table', 'translation');
const hasGateSwingClips = hasChannel('GATE_Blade动作', 'GATE_Blade', 'rotation') &&
  hasChannel('GATE_Blade.001动作', 'GATE_Blade.001', 'rotation') &&
  !hasChannel('GATE_Blade动作', 'GATE_Blade', 'translation');
const hasSloganBoards = names.has('Slogan_Board_Left') && names.has('Slogan_Board_Rear') &&
  names.has('Slogan_Safety_Left') && names.has('Slogan_Safety_Rear');
const hasGatePivotParts = names.has('GATE_PivotBase') && names.has('GATE_RotaryAct') && names.has('GATE_PivotPin') &&
  !names.has('GATE_CylBody');
const hasWarehouseLogistics = ['AMR_001', 'TRAY_OUT_001', 'TRAY_LIFT_001', 'WAREHOUSE_001'].every(n => names.has(n));

console.log(JSON.stringify({
  bytes: buf.length,
  generator: (json.asset && json.asset.generator) || '',
  scenes: (json.scenes || []).length,
  nodes: (json.nodes || []).length,
  meshes: (json.meshes || []).length,
  prims,
  tris,
  materials: mats.length,
  texturedMats: textured,
  noBaseColorNoTex: noColor,
  images: (json.images || []).length,
  textures: (json.textures || []).length,
  animations: anims.length,
  has_hall_roof: names.has('hall_roof'),
  has_hall_back: names.has('hall_back'),
  has_hall_front: names.has('hall_front'),
  has_floor_slab: names.has('floor_slab'),
  has_air_station: names.has('AIR_STATION_001'),
  has_tray_plate: names.has('TRAY_Plate'),
  has_slat: names.has('slat'),
  has_old_wall: names.has('外围护实墙'),
  has_old_roof: names.has('完整屋面防水层'),
  has_old_column: names.has('框架柱'),
  has_workpiece_clip: anims.some(n => n.includes('PART_009-R10C05')),
  has_cnc_motion_clips: hasCncMotionClips,
  has_gate_swing_clips: hasGateSwingClips,
  has_slogan_boards: hasSloganBoards,
  has_gate_pivot_parts: hasGatePivotParts,
  has_warehouse_logistics: hasWarehouseLogistics
}));
