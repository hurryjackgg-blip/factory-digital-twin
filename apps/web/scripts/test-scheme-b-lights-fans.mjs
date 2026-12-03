import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as T from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {fitProductionHall,prepareExhaustFans} from '../../../models/continuous-factory-web/hall-layout.js';
const bytes=readFileSync(process.argv[2]||new URL('../../../models/continuous-factory-web/factory-hall-active.glb',import.meta.url));
const loader=new GLTFLoader();
loader.register(()=>({name:'skip-textures-for-geometry-check',loadTexture:()=>Promise.resolve(null)}));
const readGLB=data=>loader.parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength),'');
const g=await readGLB(bytes);
const rearWall=await readGLB(readFileSync(new URL('../../../models/continuous-factory-web/hall-back-fan-opening.glb',import.meta.url)));
const fans=prepareExhaustFans(T,g.scene,rearWall.scene.getObjectByName('hall_back').geometry);
const meshes=[];g.scene.traverse(o=>{if(o.isMesh)meshes.push(o)});
assert.equal(fans.length,5);
const find=n=>{const o=g.scene.getObjectByName(n);assert.ok(o,`Missing ${n}`);return o};
for(const n of ['hall_front','hall_end_right','hall_back','hall_end_left','hall_roof'])find(n);
assert.equal(meshes.filter(o=>o.userData.Hall_Layer==='ground').length,2);
assert.ok(meshes.filter(o=>o.userData.Hall_Layer==='roof').length>=27);
const box=o=>new T.Box3().setFromObject(o);
const bounds=(objects,n)=>{let lo=Infinity,hi=-Infinity;for(const o of objects){const b=box(o);for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const q=new T.Vector3(x,y,z).dot(n);lo=Math.min(lo,q);hi=Math.max(hi,q)}}return [lo,hi]};
const specs=[[-20.85,5.45,4.75,1,0,0,'hall_end_left'],[-20.85,5.45,-4.75,1,0,0,'hall_end_left'],[-14,5.45,-5.85,0,0,1,'hall_back'],[-6,5.45,-5.85,0,0,1,'hall_back'],[2,5.45,-5.85,0,0,1,'hall_back']];
let rays=0;const fanChecks=[];
for(let i=0;i<specs.length;i++){
 const pre=`RF3_Fan_${String(i).padStart(2,'0')}_`,rear=`EM5_Fan_${String(i).padStart(2,'0')}_`;
 const [x,y,z,nx,ny,nz,wallname]=specs[i],center=new T.Vector3(x,y,z),n=new T.Vector3(nx,ny,nz),axis=center.dot(n);
 const blades=meshes.filter(o=>o.name.startsWith(pre)&&o.name.includes('_Blade_'));
 assert.equal(blades.length,4);assert.equal(meshes.filter(o=>o.name.startsWith(pre+'护网_')).length,5);
 const rearparts=meshes.filter(o=>o.name.startsWith(rear)&&/后网/.test(o.name));assert.equal(rearparts.length,26);
 const panel=bounds([find(pre+'方形面板')],n);assert.ok(Math.abs(panel[0]-(axis+.15))<.001,'Panel must sit flush inside wall');
 const face=box(find(pre+'方形面板')).union(box(find(rear+'室外护网边框')));
 if(i<2){
  for(const trim of meshes.filter(o=>/^side_(?:glass|frame|mullion)/.test(o.name)&&box(o).min.x<-20)){
   const window=box(trim);
   assert.ok(face.min.z-window.max.z>.45||window.min.z-face.max.z>.45,'End fan must clear the window and its frame');
  }
 }else for(const trim of meshes.filter(o=>o.name.startsWith('rear_window'))){
  const window=box(trim);
  assert.ok(face.min.x>window.max.x||window.min.x>face.max.x,'Rear fan must clear the windows');
 }
 const motor=meshes.filter(o=>o.name.startsWith(pre)&&/电机|轮盘|轴盖|饰环|Blade/.test(o.name));
 const gap=bounds(motor,n)[0]-bounds(rearparts,n)[1];assert.ok(gap>.018,'Rear grille must clear motor and rotor');
 assert.ok(bounds(rearparts,n)[1]<axis-.15,'Rear grille must be outside wall');
 const wall=find(wallname);wall.material=wall.material.clone();wall.material.side=T.DoubleSide;
 const u=new T.Vector3(0,1,0),v=new T.Vector3().crossVectors(n,u);
 for(const radius of [0,.1,.2,.28,.40])for(let j=0;j<(radius?8:1);j++)for(const sign of [-1,1]){
  const origin=center.clone().addScaledVector(u,radius*Math.sin(j*Math.PI/4)).addScaledVector(v,radius*Math.cos(j*Math.PI/4)).addScaledVector(n,sign*.5);
  assert.equal(new T.Raycaster(origin,n.clone().multiplyScalar(-sign),0,1).intersectObject(wall,false).length,0,'Blocked wall opening');rays++;
 }
 assert.ok(new T.Raycaster(center.clone().addScaledVector(u,.50).addScaledVector(n,.5),n.clone().negate(),0,1).intersectObject(wall,false).length,'Wall around hole must remain');
 fanChecks.push({i,panelFlush:true,rearGap:gap});
}
const door=box(find('side_door'));
assert.ok(door.max.x-door.min.x<.10&&door.max.z-door.min.z>.99,'End door must sit flat against the wall');
const doorRay=new T.Raycaster(new T.Vector3(-22,1.1,0),new T.Vector3(1,0,0),0,2);
assert.equal(doorRay.intersectObject(find('hall_end_left')).length,0,'Door opening must match the leaf');
assert.ok(doorRay.intersectObject(find('side_door')).length>0,'Door leaf must fill the opening');

const workshopRoof=box(find('hall_roof')),officeRoof=box(find('office_roof'));
assert.ok(Math.abs(workshopRoof.max.x-officeRoof.min.x)<.001,'The two roofs must meet at the joint');
const roofMesh=find('hall_roof');
const undersideDepth=(object,x,z)=>{
 const ray=new T.Raycaster(new T.Vector3(x,workshopRoof.min.y-.1,z),new T.Vector3(0,1,0),0,5);
 const material=object.material;
 const sides=(Array.isArray(material)?material:[material]).map(m=>[m,m.side]);
 try{
  for(const [m] of sides)m.side=T.DoubleSide;
  return ray.intersectObject(object,false)[0]?.point.y;
 }finally{for(const [m,side] of sides)m.side=side;}
};
const checkRoofContact=(object,x,z)=>{
 const ray=new T.Raycaster(new T.Vector3(x,11,z),new T.Vector3(0,-1,0),0,5);
 const top=ray.intersectObject(roofMesh,false)[0]?.point.y;
 const bottom=undersideDepth(object,x,z);
 assert.ok(top!==undefined&&bottom!==undefined&&bottom<=top+.001,`${object.name} floats above roof at ${x}, ${z}`);
};
for(let i=0;i<4;i++){
 const monitor=find(i?`roof_monitor00${i}`:'roof_monitor');
 const cap=find(i?`monitor_cap00${i}`:'monitor_cap');
 const b=box(monitor);
 for(const x of [b.min.x+.04,b.max.x-.04]){
  for(const z of [b.min.z+.04,(b.min.z+b.max.z)/2,b.max.z-.04])checkRoofContact(monitor,x,z);
 }
 assert.ok(b.intersectsBox(box(cap)),'Rooftop cover must meet its pedestal');
}
for(const seam of meshes.filter(o=>o.name.startsWith('roof_seam'))){
 const b=box(seam);
 for(const fraction of [.1,.5,.9])checkRoofContact(seam,(b.min.x+b.max.x)/2,b.min.z+fraction*(b.max.z-b.min.z));
}
const ridge=find('ridge_cap');
for(const x of [-20,-5,10])for(const z of [-.16,0,.16])checkRoofContact(ridge,x,z);
const landing=box(find('Office_entry_landing')),canopy=box(find('entrance_canopy'));
for(const name of ['canopy_post','canopy_post001']){
 const post=box(find(name));
 assert.ok(landing.clone().expandByScalar(.001).intersectsBox(post),'Canopy post must reach the entrance landing');
 assert.ok(canopy.intersectsBox(post),'Canopy post must reach the canopy');
}
const office=box(find('office_block'));
for(const [suffix,level] of [['',1],['001',5]]){
 const unit=box(find('ac_unit'+suffix)),grille=box(find('ac_grill'+suffix));
 assert.ok(unit.min.x-office.max.x<.09&&unit.max.z<office.max.z,'Outdoor unit must sit beside the office side wall');
 assert.ok(grille.max.x>unit.max.x,'Grille must face away from the building');
 for(const side of [-1,1]){
  const plate=box(find(`Office_AC_wall_plate_${level}_${side}`));
  const arm=box(find(`Office_AC_support_arm_${level}_${side}`));
  const brace=box(find(`Office_AC_brace_${level}_${side}`));
  assert.ok(plate.min.x<=office.max.x&&arm.intersectsBox(plate)&&arm.intersectsBox(unit),'Wall plate and arm must support the outdoor unit');
  assert.ok(brace.intersectsBox(plate)&&brace.intersectsBox(arm),'Brace must join the plate and arm');
 }
}
for(let i=0;i<14;i++){
 const pre=`RF3_Lamp_${String(i).padStart(2,'0')}_`;
 assert.equal(meshes.filter(o=>o.name.startsWith(pre+'长散热鳍片_')).length,5);
 const body=box(find(pre+'黑色灯身'));
 for(let k=0;k<2;k++){
  const rod=box(find(`SB_Lamp_${String(i).padStart(2,'0')}_吊杆_${k}`));
  assert.ok(rod.clone().expandByScalar(.003).intersectsBox(body),`Suspension rod must touch lamp body ${i}/${k}: ${JSON.stringify({rod,body})}`);
  const p=rod.getCenter(new T.Vector3());p.y=body.max.y+.01;
  const hits=new T.Raycaster(p,new T.Vector3(0,1,0),0,4).intersectObject(find('hall_roof'),false);assert.ok(hits.length,'Lamp must hang below roof');
  assert.ok(Math.abs(hits[0].point.y-rod.max.y)<.012,'Suspension rod must reach roof');
 }
}
for(const angle of [.44,1.07,2.32,4.7]){
 for(const {bounds,rotors} of fans){
  assert.equal(rotors.length,11);
  for(const {part,initialRotation} of rotors){
   part.quaternion.copy(initialRotation);
   part.rotateX(angle);
   assert.ok(part.getWorldPosition(new T.Vector3()).distanceTo(bounds.center)<.001,'Fan center must stay fixed while spinning');
   assert.ok(part.quaternion.angleTo(initialRotation)>.01,'Each rotor part must rotate');
  }
 }
 g.scene.updateMatrixWorld(true);
 for(let i=0;i<specs.length;i++){
  const pre=`RF3_Fan_${String(i).padStart(2,'0')}_`,n=new T.Vector3(...specs[i].slice(3,6)),axis=new T.Vector3(...specs[i].slice(0,3)).dot(n);
  const b=bounds(meshes.filter(o=>o.name.startsWith(pre)&&o.name.includes('_Blade_')),n);
  assert.ok(b[0]>axis-.15&&b[1]<axis+.15,'Moving blades must stay embedded inside wall depth');
 }
}
fitProductionHall(T,g.scene);assert.equal(g.scene.scale.x,.68);assert.ok(Math.abs(g.scene.position.x-3.4)<1e-9);
assert.ok(Math.abs(g.scene.localToWorld(new T.Vector3(-5,0,0)).x)<1e-9);
console.log(JSON.stringify({fans:fans.length,bladesEach:4,lamps:14,roofConnectedRods:28,wallOpeningRays:rays,animationChecks:4,fanChecks,schemeBScale:g.scene.scale.x}));
