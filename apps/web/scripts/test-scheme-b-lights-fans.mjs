import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as T from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {fitProductionHall} from '../../../models/continuous-factory-web/hall-layout.js';
const bytes=readFileSync(new URL('../../../models/continuous-factory-web/factory-hall-active.glb',import.meta.url));
const g=await new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
const meshes=[],fans=[];g.scene.updateMatrixWorld(true);
g.scene.traverse(o=>{if(o.isMesh)meshes.push(o);if(o.name.startsWith('Hall_Fan_'))fans.push(o)});
assert.equal(fans.length,4);assert.equal(g.animations.length,4);
const find=n=>{const o=g.scene.getObjectByName(n);assert.ok(o,`Missing ${n}`);return o};
for(const n of ['hall_front','hall_end_right','hall_back','hall_end_left','hall_roof'])find(n);
assert.equal(meshes.filter(o=>o.userData.Hall_Layer==='ground').length,2);
assert.equal(meshes.filter(o=>o.userData.Hall_Layer==='roof').length,29);
const box=o=>new T.Box3().setFromObject(o);
const bounds=(objects,n)=>{let lo=Infinity,hi=-Infinity;for(const o of objects){const b=box(o);for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const q=new T.Vector3(x,y,z).dot(n);lo=Math.min(lo,q);hi=Math.max(hi,q)}}return [lo,hi]};
const specs=[[-20.85,5.45,3.5,1,0,0,'hall_end_left'],[-20.85,5.45,-3.5,1,0,0,'hall_end_left'],[-14,5.45,-5.85,0,0,1,'hall_back'],[-6,5.45,-5.85,0,0,1,'hall_back']];
let rays=0;const fanChecks=[];
for(let i=0;i<4;i++){
 const pre=`RF3_Fan_${String(i).padStart(2,'0')}_`,rear=`EM5_Fan_${String(i).padStart(2,'0')}_`;
 const [x,y,z,nx,ny,nz,wallname]=specs[i],center=new T.Vector3(x,y,z),n=new T.Vector3(nx,ny,nz),axis=center.dot(n);
 const blades=meshes.filter(o=>o.name.startsWith(pre)&&o.name.includes('_Blade_'));
 assert.equal(blades.length,4);assert.equal(meshes.filter(o=>o.name.startsWith(pre+'护网_')).length,5);
 const rearparts=meshes.filter(o=>o.name.startsWith(rear)&&/后网/.test(o.name));assert.equal(rearparts.length,26);
 const panel=bounds([find(pre+'方形面板')],n);assert.ok(Math.abs(panel[0]-(axis+.15))<.001,'Panel must sit flush inside wall');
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
const mixer=new T.AnimationMixer(g.scene);g.animations.forEach(c=>{for(const t of c.tracks)assert.ok(T.PropertyBinding.findNode(g.scene,T.PropertyBinding.parseTrackName(t.name).nodeName),'All animation tracks bind');mixer.clipAction(c).play()});
const start=fans.map(o=>({p:o.getWorldPosition(new T.Vector3()),q:o.quaternion.clone()}));
for(const time of [.07,.17,.37,1.2]){
 mixer.setTime(time);g.scene.updateMatrixWorld(true);
 for(let i=0;i<4;i++){
  assert.ok(fans[i].getWorldPosition(new T.Vector3()).distanceTo(start[i].p)<.001,'Fan center must stay fixed while spinning');
  assert.ok(fans[i].quaternion.angleTo(start[i].q)>.01,'Each fan must rotate');
 }
 for(let i=0;i<4;i++){
  const pre=`RF3_Fan_${String(i).padStart(2,'0')}_`,n=new T.Vector3(...specs[i].slice(3,6)),axis=new T.Vector3(...specs[i].slice(0,3)).dot(n);
  const b=bounds(meshes.filter(o=>o.name.startsWith(pre)&&o.name.includes('_Blade_')),n);
  assert.ok(b[0]>axis-.15&&b[1]<axis+.15,'Moving blades must stay embedded inside wall depth');
 }
}
fitProductionHall(T,g.scene);assert.equal(g.scene.scale.x,.7);assert.equal(g.scene.position.x,3.5);
assert.ok(Math.abs(g.scene.localToWorld(new T.Vector3(-5,0,0)).x)<1e-9);
console.log(JSON.stringify({fans:4,bladesEach:4,lamps:14,roofConnectedRods:28,wallOpeningRays:rays,animationChecks:4,fanChecks,schemeBScale:.7}));
