import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {fitEquipmentMounts,fitTransferMounts} from '../../../models/continuous-factory-web/model-mounts.js';
const load=async name=>{
 const bytes=await fs.readFile(new URL('../../../models/continuous-factory-web/'+name,import.meta.url));
 return new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
};
const core=await load('motor-production-core-flow.glb'),equipmentMounts=fitEquipmentMounts(T,core.scene);
const transfer=await load('continuous-transfer.glb'),mounts=fitTransferMounts(T,transfer.scene);
const mixers=[core,transfer].map(g=>{const m=new T.AnimationMixer(g.scene);g.animations.forEach(c=>m.clipAction(c).play());return m;});
const bounds=o=>new T.Box3().setFromObject(o);
for(const t of [0,8,140,188,190,198,205,216,224,238,248,263.9]){
 mixers.forEach(m=>m.setTime(t+1/24));equipmentMounts.update();mounts.update();core.scene.updateMatrixWorld(true);transfer.scene.updateMatrixWorld(true);
 const returnPipe=core.scene.getObjectByName('工艺管路_·_horizontal_return'),first=core.scene.getObjectByName('储液回液_连接管_1');
 assert(bounds(returnPipe).intersectsBox(bounds(first)),'Tank return branch is disconnected');
 for(let i=1;i<3;i++)assert(bounds(core.scene.getObjectByName('储液回液_连接管_'+i)).intersectsBox(bounds(core.scene.getObjectByName('储液回液_连接管_'+(i+1)))),'Tank return elbow is disconnected');
 const flange=core.scene.getObjectByName('储液回液_接管法兰'),tank=core.scene.getObjectByName('Part__Feature662');
 assert(bounds(flange).intersectsBox(bounds(tank)),'Tank return flange does not reach source nozzle');
 assert(new T.Raycaster(new T.Vector3(-4.144,1.08,1.7009),new T.Vector3(0,-1,0),0,.04).intersectObject(tank,false).length,'Tank return must terminate on the CAD nozzle surface');
 for(const name of ['Boost_Status','Circulation_Status','Horizontal_Status','Tank_Status']){
  const base=core.scene.getObjectByName(name+'_·_状态座'),plate=core.scene.getObjectByName(name+'_底座托板');
  assert(bounds(base).intersectsBox(bounds(plate)),`${name} has detached from mounting plate at ${t}`);
  const foot=core.scene.getObjectByName(name+'_安装脚'),p=foot.position;
  const candidates=[];core.scene.traverse(o=>{if(o.isMesh&&!o.userData.Installation_Fixture){for(let a=o;a&&a!==core.scene;a=a.parent){if(a.userData.CAD_Name){if(a.userData.Equipment_ID===base.userData.Equipment_ID||a.name===base.userData.Equipment_ID.replace(/^_/,''))candidates.push(o);break;}}}});
  const hit=new T.Raycaster(p.clone().add(new T.Vector3(0,.02,0)),new T.Vector3(0,-1,0),0,.05).intersectObjects(candidates,false)[0];
  assert(hit,`${name} mounting foot does not meet source CAD`);
 }
 for(let i=1;i<=4;i++){
  const body=core.scene.getObjectByName(`V${i}_·_阀体`),stem=core.scene.getObjectByName(`V${i}_阀杆`),h=core.scene.getObjectByName(`V${i}_·_阀柄`);
  assert(bounds(body).intersectsBox(bounds(stem)),`V${i} stem detached from body`);
  assert(bounds(h).intersectsBox(bounds(stem)),`V${i} animated handle detached at ${t}`);
  const gauge=core.scene.getObjectByName(`PI${i}_·_压力表壳`),fitting=core.scene.getObjectByName(`PI${i}_螺纹接头`);
  assert(bounds(gauge).intersectsBox(bounds(fitting)),`PI${i} fitting detached`);
 }
 const fork=transfer.scene.getObjectByName('Fork_backplate'),shoe=transfer.scene.getObjectByName('托盘叉_升降滑座'),mast=transfer.scene.getObjectByName('托盘叉_升降导柱');
 assert(bounds(fork).intersectsBox(bounds(shoe)),`Pallet fork detached at ${t}`);
 assert(bounds(mast).intersectsBox(bounds(shoe)),`Fork guide detached at ${t}`);
 const guide=transfer.scene.getObjectByName('桁架Z轴_固定导向套');
 assert(bounds(guide).intersectsBox(bounds(transfer.scene.getObjectByName('Y_carriage'))),`Z guide detached from carriage at ${t}`);
 assert(bounds(guide).intersectsBox(bounds(transfer.scene.getObjectByName('Flow_Gantry_Z'))),`Z rod detached from guide at ${t}`);
 core.scene.traverse(o=>{
  if(!o.isMesh||!/^Flow_(circulation|circulation_return|horizontal_feed|horizontal_return|pressure|return|supply)_\d+$/.test(o.name))return;
  assert.equal(o.geometry.type,'ConeGeometry','Flow marker should be an arrow');
  const key=o.name.replace(/^Flow_/,'').replace(/_\d+$/,''),pipe=core.scene.getObjectByName('工艺管路_·_'+key),a=pipe.geometry.attributes.position,points=[];
  for(let i=0;i<a.count;i+=11){const p=new T.Vector3();for(let j=0;j<10;j++)p.add(new T.Vector3().fromBufferAttribute(a,i+j).applyMatrix4(pipe.matrixWorld));points.push(p.divideScalar(10));}
  const distances=points.slice(1).map((p,i)=>new T.Line3(points[i],p).closestPointToPoint(o.position,true,new T.Vector3()).distanceTo(o.position));
  assert(Math.min(...distances)<1e-6,`Flow marker left pipe centreline at ${t}`);
 });
 for(const g of [core,transfer])g.scene.traverse(o=>{if(o.userData.Installation_Fixture)assert(o.matrixWorld.elements.every(Number.isFinite),o.name);});
}
console.log('Equipment mounting and animated fork connection checks passed (12 timeline positions).');
