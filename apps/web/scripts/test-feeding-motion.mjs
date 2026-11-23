import assert from 'node:assert/strict';import fs from 'node:fs/promises';import * as T from 'three';import{GLTFLoader}from 'three/addons/loaders/GLTFLoader.js';
import {createFeedingMotion} from '../../../models/continuous-factory-web/feeding-motion.js';
const scene=new T.Scene(),mixers=[];
for(const [key,pos] of [['core',[0,0,0]],['silo',[-8.6,0,2.3]],['transfer',[0,0,0]]]){
 const b=await fs.readFile(new URL('../../../models/continuous-factory-web/releases/20261120/'+key+'.glb',import.meta.url));
 const loader=new GLTFLoader();loader.register(()=>({name:'offline-no-textures',loadTexture:()=>Promise.resolve(null)}));
 const g=await loader.parseAsync(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),'');g.scene.position.set(...pos);scene.add(g.scene);
 const m=new T.AnimationMixer(g.scene);g.animations.forEach(c=>m.clipAction(c).play());m.setTime(1/24);mixers.push(m);
}
scene.updateMatrixWorld(true);const motion=createFeedingMotion(T,scene);assert.ok(motion);
const states=new Map();
for(const t of [0,2,5,7.99,8,8.5,9,9.5,10,11,12,13,14,15,16,16.99,17,17.5,17.99,18]){
 mixers.forEach(m=>m.setTime(t+1/24));motion.update(t);scene.updateMatrixWorld(true);
 const bounds=motion.shaft.geometry.boundingBox.clone().applyMatrix4(motion.shaft.matrixWorld),center=motion.shaft.localToWorld(motion.shaft.geometry.boundingBox.getCenter(new T.Vector3()));
 assert(motion.error<.006,`Unreachable arm target at ${t}: ${motion.error}`);
 if(t<8){const supports=new T.Box3().setFromObject(motion.fixture);assert(Math.abs(bounds.min.y-supports.max.y)<.003,`Workpiece is unsupported at ${t}`);const foot=motion.fixture.getObjectByName('上料_承托底座'),fb=new T.Box3().setFromObject(foot),p=fb.getCenter(new T.Vector3());p.y=fb.min.y+.002;const hits=new T.Raycaster(p,new T.Vector3(0,-1,0),0,.006).intersectObject(scene.getObjectByName('Magazine_Carrier_14'),true);assert(hits.length,'Fixture must sit on the original carrier surface')}
 if(t>=9&&t<16.9){assert(center.distanceTo(motion.tcp.getWorldPosition(new T.Vector3()))<.003,`Workpiece detached from gripper at ${t}`);for(const{m}of motion.fingers)assert(new T.Box3().setFromObject(m).expandByScalar(.004).intersectsBox(bounds),`Gripper does not contact workpiece at ${t}`)}
 if(t>=9&&t<16.9)for(const {m,sign}of motion.fingers){const box=new T.Box3().setFromObject(m),origin=center.clone().add(new T.Vector3(sign*.2,0,0)),hit=new T.Raycaster(origin,new T.Vector3(-sign,0,0),0,.4).intersectObject(motion.shaft,false)[0];assert(hit,'No shaft surface at gripping height');assert(Math.abs(hit.point.x-(sign>0?box.min.x:box.max.x))<.002,'Jaw must touch the actual shaft surface')}
 if(t<8)for(const pad of motion.fixture.children.filter(o=>o.name==='上料_轴件支承垫')){const b=new T.Box3().setFromObject(pad),origin=b.getCenter(new T.Vector3());origin.y=b.max.y-.002;const hit=new T.Raycaster(origin,new T.Vector3(0,1,0),0,.01).intersectObject(motion.shaft,false)[0];assert(hit&&Math.abs(hit.point.y-b.max.y)<.002,'Pads must support actual shaft geometry')}
 if(t>=16.7&&t<=18)for(const pad of motion.receiver.children.filter(o=>o.name==='上料_入口承托垫')){const b=new T.Box3().setFromObject(pad),p=b.getCenter(new T.Vector3());p.y=b.max.y-.002;const hit=new T.Raycaster(p,new T.Vector3(0,1,0),0,.01).intersectObject(motion.shaft,false)[0];assert(hit&&Math.abs(hit.point.y-b.max.y)<.002,'Receiver must support the actual shaft before release')}
 states.set(t,center.clone());
}
assert(states.get(17.99).distanceTo(states.get(18))<.01,'Discontinuous release to inlet');
for(const t of [12,0,17,5,9]){mixers.forEach(m=>m.setTime(t+1/24));motion.update(t);scene.updateMatrixWorld(true);assert(motion.shaft.localToWorld(motion.shaft.geometry.boundingBox.getCenter(new T.Vector3())).distanceTo(states.get(t))<.0001,`Seek is not deterministic at ${t}`)}
let previous=null;for(let i=0;i<=180;i++){const t=i/10;mixers.forEach(m=>m.setTime(t+1/24));motion.update(t);const p=motion.joints.map(j=>j.getWorldPosition(new T.Vector3()));if(previous)assert(Math.max(...p.map((v,k)=>v.distanceTo(previous[k])))<.15,`Elbow branch flip at ${t}`);previous=p;assert(motion.error<.003,`Flange misses route at ${t}`)}
console.log('Feeding verified: supported stock, reachable joints, closed-gripper contact, continuous release and timeline seek.');
