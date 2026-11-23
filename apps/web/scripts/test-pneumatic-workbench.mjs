import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {assignPneumaticWorkbench} from '../../../models/continuous-factory-web/model-mounts.js';
const load=async name=>{
 const bytes=await fs.readFile(new URL('../../../models/continuous-factory-web/'+name,import.meta.url));
 const loader=new GLTFLoader();
 loader.register(()=>({name:'offline-no-textures',loadTexture:()=>Promise.resolve(null)}));
 return loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
};
const bench=await load('releases/20261120/workbench.glb');assignPneumaticWorkbench(T,bench.scene);
const unit=await load('releases/20261120/accessories.glb');unit.scene.position.set(7,.93,2.45);unit.scene.updateMatrixWorld(true);bench.scene.updateMatrixWorld(true);
const box=o=>new T.Box3().setFromObject(o);
const top=bench.scene.getObjectByName('检修工作台台面'),plate=bench.scene.getObjectByName('气动定位_安装垫板');
assert(box(top).intersectsBox(box(plate)),'Mounting plate must touch workbench');
assert(box(plate).intersectsBox(box(unit.scene)),'Pneumatic CAD must rest on mounting plate');
for(const name of ['检修工作台腿','检修工作台腿001']){
 const leg=bench.scene.getObjectByName(name);assert(box(top).intersectsBox(box(leg)),'Leg must touch bench');assert(Math.abs(box(leg).min.y)<.001,'Leg must reach floor');
}
for(const mode of ['hide-hall','isolate-device']){
 bench.scene.traverse(o=>{if(!o.isMesh)return;o.visible=mode==='hide-hall'?!o.userData.Hall_Layer:o.userData.Equipment_ID==='cad_accessories';});
 for(const name of ['检修工作台台面','检修工作台腿','检修工作台腿001','工具柜','气动定位_安装垫板']){
  const mesh=bench.scene.getObjectByName(name);assert(mesh.visible,`${name} disappeared in ${mode}`);assert(!mesh.userData.Facility_Shell);
 }
}
console.log('Pneumatic workbench stays connected and visible with hall hidden or equipment isolated.');
