import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {installDeliveredFacade,installDeliveredRoof,prepareSchemeBHall,prepareExhaustFans} from '../../../models/continuous-factory-web/hall-layout.js';
import {fitReviewedProductionHall} from '../../../models/continuous-factory-web/hall-production-fit.js';
import {prepareHallVisibility,updateHallVisibility} from '../../../models/continuous-factory-web/hall-visibility.js';
import {openWarehouseRoom} from '../../../models/continuous-factory-web/warehouse-motion.js';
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

// The S49 export carries the updated facade alongside the production line.
// Verify that the installed parts replace the old shell details and follow
// the existing hall controls once the geometry has been fitted.
const delivered = await load(new URL('releases/v46/factory.glb', web));
const updatedHall = await load(new URL('factory-hall-active.glb', web));
const facade = updatedHall.scene;
const oldEntrance = facade.getObjectByName('entrance_frame');
const oldWindow = facade.getObjectByName('window_glass');
const equipment = delivered.scene.getObjectByName('AMR_001');
const equipmentTransform = equipment.matrix.toArray();
const newEntrance = delivered.scene.getObjectByName('entrance_frame');
const newWindow = delivered.scene.getObjectByName('window_glass');
installDeliveredRoof(T, delivered.scene, facade);
assert.ok(installDeliveredFacade(T, delivered.scene, facade));
assert.equal(oldEntrance.parent, null);
assert.equal(oldWindow.parent, null);
assert.equal(facade.getObjectByName('entrance_frame'), newEntrance);
assert.equal(facade.getObjectByName('window_glass'), newWindow);
assert.ok(equipment.parent);
assert.deepEqual(equipment.matrix.toArray(), equipmentTransform);
assert.ok(!facade.children.some(object => /^slat|^Roller_|^Office_Door_/.test(object.name)));
prepareSchemeBHall(T, facade);
prepareExhaustFans(T, facade, rear.scene.getObjectByName('hall_back').geometry.clone(), { omitMiddleRearFan: true });
fitReviewedProductionHall(T, facade);
prepareHallVisibility(facade);

const windows = ['side_glass', 'side_glass.001', 'side_glass.002'].map(name => facade.getObjectByName(name));
const frameMaterial = facade.getObjectByName('side_frame_bottom.001').material;
const glassMaterial = windows[1].material;
assert.equal(glassMaterial.name, 'S17_glass_reflective');
assert.equal(glassMaterial.emissive.getHex(), 0);
assert.equal(glassMaterial.emissiveIntensity, 0);
for (const index of [0, 1, 2]) {
  const suffix = index ? '.' + String(index).padStart(3, '0') : '';
  const glass = windows[index];
  assert.equal(glass.material, glassMaterial, 'West windows must share the corrected glass');
  assert.equal(facade.getObjectByName('side_frame_bottom' + suffix).material, frameMaterial);
}
assert.ok(Math.abs(bounds(windows[0]).getCenter(new T.Vector3()).y - bounds(windows[2]).getCenter(new T.Vector3()).y) < .001);
const grille00 = bounds(facade.getObjectByName('EM5_Fan_00_室外护网边框'));
const grille01 = bounds(facade.getObjectByName('EM5_Fan_01_室外护网边框'));
assert.ok(grille00.min.z > bounds(windows[0]).max.z, 'Left fan clearance');
assert.ok(grille01.max.z < bounds(windows[2]).min.z, 'Right fan clearance');

const shutters = facade.children.filter(object => /卷帘门_新_0[1-5]$/.test(object.userData.name ?? object.name));
assert.equal(shutters.length, 5);
for (const shutter of shutters) {
  const shutterBounds = new T.Box3().setFromObject(shutter, true);
  assert.ok(Math.abs(shutterBounds.min.y) < 1e-5, 'Shutter must meet the walking surface');
  assert.ok(shutter.userData.Hide_In_Cutaway, 'Front shutter must follow cutaway');
}
const mainRoof = facade.getObjectByName('hall_roof');
const officeRoof = facade.getObjectByName('office_roof');
assert.ok(Math.abs(bounds(mainRoof).max.x - bounds(officeRoof).min.x) < .002, 'Roof joint must meet');
const roofClosures = ['rear', 'front'].map(side => facade.getObjectByName('roof_junction_closure_' + side));
const flatRoofBounds = bounds(officeRoof);
const pitchedRoofBounds = bounds(mainRoof);
const gableBounds = bounds(facade.getObjectByName('gable_right'));
for (const [index, closure] of roofClosures.entries()) {
  assert.ok(closure?.isMesh, 'Both roof junction ends need a metal closure');
  const edge = index === 0 ? gableBounds.min.z : gableBounds.max.z;
  const direction = index === 0 ? 1 : -1;
  const roofRay = new T.Raycaster(new T.Vector3(pitchedRoofBounds.max.x - .07, flatRoofBounds.max.y + 1, 0), new T.Vector3(0, -1, 0));
  for (const distance of [.05, .5, 1]) {
    const z = edge + direction * distance;
    roofRay.ray.origin.z = z;
    const roofHit = roofRay.intersectObject(mainRoof, true)[0];
    assert.ok(roofHit, 'Pitched roof must extend beneath the closure');
    for (const y of [roofHit.point.y + .012, flatRoofBounds.min.y - .012]) {
      const seamRay = new T.Raycaster(new T.Vector3(flatRoofBounds.min.x - .15, y, z), new T.Vector3(1, 0, 0), 0, .3);
      assert.ok(seamRay.intersectObject(closure).length, 'Gap at warehouse roof junction');
    }
  }
}
const landing = facade.getObjectByName('Office_entry_landing');
assert.ok(Math.abs(bounds(landing).max.y - bounds(facade.getObjectByName('canopy_post')).min.y) < .001);
const facadeMeshes = [];
facade.traverse(object => { if (object.isMesh) facadeMeshes.push(object); });
for (const cutaway of [false, true]) {
  updateHallVisibility(facadeMeshes, { shell: true, cutaway, showRoof: !cutaway, isolated: false, selectedKey: 'all' });
  for (const object of [newEntrance, newWindow, mainRoof, officeRoof, ...roofClosures, ...shutters]) {
    object.traverse(child => { if (child.isMesh) assert.equal(child.visible, !cutaway, child.name); });
  }
}
const warehouse = openWarehouseRoom(T, facade);
assert.ok(warehouse, 'The exterior update must keep the AMR warehouse opening');
assert.equal(warehouse.doorWidth, 2.14);
assert.ok(Math.abs(warehouse.floorY) < 1e-5);
console.log('Delivered v46 facade, roof joint, floor contact, cutaway and warehouse opening verified.');
