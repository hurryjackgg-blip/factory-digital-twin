import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const root=new URL('../../../models/continuous-factory-web/',import.meta.url);
const manifest=JSON.parse(await readFile(new URL('releases/20261120/manifest.json',root),'utf8'));
assert.equal(manifest.sourceSha256,'9f89b3bda249852ff5dac44c602447fddf4c32011e58fdad28885f49a3726bf4');
const names=new Set();let animations=0;
assert.ok(!manifest.files.hall,'The production release must not carry the retired hall');
for(const key of ['core','silo','assembly','accessories','belt','transfer','workbench']){
 const entry=manifest.files[key];assert.ok(entry,`missing ${key}`);
 const bytes=await readFile(new URL(entry.path,root));
 assert.equal(bytes.length,entry.bytes);assert.equal(createHash('sha256').update(bytes).digest('hex'),entry.sha256);
 assert.equal(bytes.readUInt32LE(0),0x46546c67);assert.equal(bytes.readUInt32LE(8),bytes.length);
 const gltf=JSON.parse(bytes.subarray(20,20+bytes.readUInt32LE(12)).toString());
 for(const node of gltf.nodes||[])names.add(node.name);
 for(const a of gltf.accessors||[])for(const v of [...(a.min||[]),...(a.max||[])])assert.ok(Number.isFinite(v));
 animations+=(gltf.animations||[]).length;
 console.log(`${key}: ${gltf.nodes.length} nodes, ${(gltf.animations||[]).length} animation clips`);
}
for(const name of ['ESTOP_POST_001','HMI_STAND_001','Flow_AX001','CAD_silo','检修工作台台面'])assert.ok(names.has(name),`latest part missing: ${name}`);
assert.ok(animations>0,'animations were lost');
console.log('Latest model release: source, hashes, geometry bounds, new equipment and animations verified.');
