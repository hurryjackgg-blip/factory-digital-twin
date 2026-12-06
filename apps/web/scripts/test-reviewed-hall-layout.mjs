import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {prepareSchemeBHall,prepareExhaustFans} from '../../../models/continuous-factory-web/hall-layout.js';
import {fitReviewedProductionHall} from '../../../models/continuous-factory-web/hall-production-fit.js';
import {prepareHallVisibility,updateHallVisibility} from '../../../models/continuous-factory-web/hall-visibility.js';
const web=new URL('../../../models/continuous-factory-web/',import.meta.url);
async function load(path){const b=readFileSync(path);const loader=new GLTFLoader();loader.register(()=>({name:'geometry-only',loadTexture:()=>Promise.resolve(null)}));return loader.parseAsync(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),'');}
const hall=await load(process.argv[2]||new URL('factory-hall-active.glb',web));
const rear=await load(process.argv[3]||new URL('hall-back-fan-opening.glb',web));
prepareSchemeBHall(T,hall.scene);
const fans=prepareExhaustFans(T,hall.scene,rear.scene.getObjectByName('hall_back').geometry);
const bounds=o=>new T.Box3().setFromObject(o);
const rigid=hall.scene.children.filter(o=>/^(?:RF3|EM5)_Fan_|^(?:RF3|SB)_Lamp_/.test(o.name));
const sizes=new Map(rigid.map(o=>[o,bounds(o).getSize(new T.Vector3())]));
const result=fitReviewedProductionHall(T,hall.scene);
prepareHallVisibility(hall.scene);
assert.equal(fans.length,5);
for(const[o,size]of sizes)assert.ok(size.distanceTo(bounds(o).getSize(new T.Vector3()))<1e-4,'Distorted hardware: '+o.name);
assert.ok(Math.abs(bounds(hall.scene.getObjectByName('hall_back')).max.z+5.66)<1e-5);
assert.ok(Math.abs(bounds(hall.scene.getObjectByName('hall_front')).min.z-4.55)<1e-5);
assert.ok(Math.abs(bounds(hall.scene.getObjectByName('floor_slab')).max.y)<1e-5);
const fire=hall.scene.children.filter(o=>o.userData.Equipment_ID==='hall_fire_safety');
const cabinets=[-1,1].map(side=>{const b=new T.Box3();fire.filter(o=>o.name.startsWith('110')&&Math.sign(bounds(o).getCenter(new T.Vector3()).x)===side).forEach(o=>b.union(bounds(o)));return b;});
for(let i=0;i<2;i++){
 assert.ok(Math.abs(cabinets[i].getCenter(new T.Vector3()).x-(i?9.3:-9.3))<1e-5);
 assert.ok(Math.abs(cabinets[i].min.y)<1e-5);
}
const extinguishers=fire.filter(o=>o.name.startsWith('extinguisher_body'));
assert.equal(extinguishers.length,4);
for(const o of extinguishers)assert.ok(Math.abs(bounds(o).min.y)<1e-5);
for(const fan of fans){
 const part=fan.rotors[0].part,c=part.getWorldPosition(new T.Vector3());
 const wall=hall.scene.getObjectByName(part.name.match(/Fan_0[01]_/)?'hall_end_left':'hall_back');
 wall.traverse(o=>{if(o.isMesh){const materials=Array.isArray(o.material)?o.material:[o.material];materials.forEach(m=>m.side=T.DoubleSide);}});
 const end=wall.name==='hall_end_left';
 for(const angle of [0,Math.PI/2,Math.PI,Math.PI*1.5]){
  const origin=c.clone();origin.y+=.20*Math.sin(angle);origin[end?'z':'x']+=.20*Math.cos(angle);origin[end?'x':'z']-=.5;
  const ray=new T.Raycaster(origin,new T.Vector3(end?1:0,0,end?0:1),0,1);
  assert.equal(ray.intersectObject(wall,true).length,0,'Blocked fan opening '+part.name);
 }
}
const state=hall.scene.children.map(o=>o.matrix.toArray());
fitReviewedProductionHall(T,hall.scene);
hall.scene.children.forEach((o,i)=>assert.deepEqual(o.matrix.toArray(),state[i],'Layout applied twice'));
const meshes=[];hall.scene.traverse(o=>{if(o.isMesh)meshes.push(o);});
for(const shell of [false,true]){
 updateHallVisibility(meshes,{shell,cutaway:true,showRoof:false,isolated:false,selectedKey:'all'});
 for(const part of meshes.filter(o=>o.userData.Equipment_ID==='hall_fire_safety'))assert.equal(part.visible,shell);
}
console.log(JSON.stringify({fans:5,rigidParts:rigid.length,fireCabinets:2,extinguishers:4,floorContact:true,fanOpenings:true,layout:result}));
