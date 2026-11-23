import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {prepareSchemeBHall} from '../../../models/continuous-factory-web/hall-layout.js';
import {prepareHallVisibility,updateHallVisibility} from '../../../models/continuous-factory-web/hall-visibility.js';

const bytes=await readFile(new URL('../../../models/continuous-factory-web/factory-hall-active.glb',import.meta.url));
const loader=new GLTFLoader();
loader.register(()=>({name:'skip-textures-for-geometry-check',loadTexture:()=>Promise.resolve(null)}));
const {scene}=await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'');
prepareSchemeBHall(T,scene);
prepareHallVisibility(scene);

const meshes=[];
scene.traverse(object=>{if(object.isMesh)meshes.push(object)});
const front=scene.getObjectByName('hall_front');
const rear=scene.getObjectByName('hall_back');
const left=scene.getObjectByName('hall_end_left');
const roof=scene.getObjectByName('hall_roof');
const roofTrimNames=['gable_left','gable_right','fascia','fascia001','office_roof','office_parapet','office_ceiling'];
const roofTrimRoots=roofTrimNames.map(name=>{
 const object=scene.getObjectByName(name);
 assert.ok(object,`Missing roof detail: ${name}`);
 return object;
});
const roofTrimMeshes=[];
for(const object of roofTrimRoots)object.traverse(part=>{if(part.isMesh)roofTrimMeshes.push(part)});
const wallFixtures=['side_door','side_glass','rear_window','office_block','entrance_canopy'].map(name=>{
 const object=scene.getObjectByName(name);
 assert.ok(object,`Missing wall fixture: ${name}`);
 return object;
});
const floor=scene.getObjectByName('floor_slab');
const plinth=scene.getObjectByName('plinth');
const lamps=meshes.filter(mesh=>mesh.userData.Hall_Attached_To_Roof);
const fans=meshes.filter(mesh=>mesh.userData.Equipment_ID==='hall_services'&&!mesh.userData.Hall_Attached_To_Roof);
const fireFixtures=scene.children.filter(object=>object.userData.Equipment_ID==='hall_fire_safety');
const fireMeshes=meshes.filter(mesh=>mesh.userData.Equipment_ID==='hall_fire_safety');
assert.equal(fireFixtures.filter(object=>object.userData.Prop_Type==='fire_hydrant_cabinet').length,2);
assert.equal(fireFixtures.filter(object=>object.userData.Prop_Type==='fire_extinguisher').length,4);
assert.ok(fireMeshes.length>0);
assert.equal(lamps.filter(mesh=>mesh.name.endsWith('黑色灯身')).length,14);
assert.equal(fans.filter(mesh=>mesh.name.endsWith('方形面板')).length,4);

const floorBounds=new T.Box3().setFromObject(floor);
const plinthBounds=new T.Box3().setFromObject(plinth);
assert.ok(Math.abs(floorBounds.max.y)<1e-6,'The existing equipment feet need the floor at y=0');
assert.ok(Math.abs(plinthBounds.max.y-floorBounds.min.y)<1e-6,'The plinth must stay below the slab');
const rearWall=new T.Box3().setFromObject(rear);
const fixtureBounds=fireFixtures.map(object=>{
 const box=new T.Box3().setFromObject(object);
 assert.ok(Math.abs(box.min.y-floorBounds.max.y)<1e-5,'Fire fixture must sit on the floor');
 assert.ok(box.min.z>=rearWall.max.z-1e-5&&box.min.z-rearWall.max.z<.28,'Fire fixture must be inside the rear wall');
 if(object.userData.Prop_Type==='fire_extinguisher')assert.ok(Math.abs(box.max.y-box.min.y-.58)<.001);
 return box;
});
for(const [index,box] of fixtureBounds.entries()){
 assert.ok(fixtureBounds.slice(index+1).every(other=>!other.intersectsBox(box)),'Fire fixtures must not intersect one another');
}

const state={shell:true,cutaway:false,showRoof:true,isolated:false,selectedKey:'all'};
for(const view of [state,{...state,showRoof:false},{...state,cutaway:true},{...state,cutaway:true,showRoof:false},{...state,shell:false},state]){
 updateHallVisibility(meshes,view);
 assert.equal(front.visible,view.shell&&!view.cutaway);
 assert.equal(rear.visible,view.shell);
 assert.equal(left.visible,view.shell);
 assert.equal(roof.visible,view.shell&&view.showRoof);
 for(const part of roofTrimMeshes)assert.equal(part.visible,roof.visible,`${part.name} must follow the roof switch`);
 assert.equal(floor.visible,true);
 assert.ok(lamps.every(mesh=>mesh.visible===roof.visible),'All suspended lamp parts must follow the roof');
 assert.ok(fans.every(mesh=>mesh.visible===rear.visible),'All fan parts must follow their walls');
 assert.ok(fireMeshes.every(mesh=>mesh.visible===rear.visible),'Fire fixtures must follow the rear wall');
}
updateHallVisibility(meshes,{...state,showRoof:false});
for(const object of wallFixtures){
 object.traverse(part=>{if(part.isMesh)assert.ok(part.visible,`${part.name} must stay visible when only the roof is hidden`)});
}
const office=scene.getObjectByName('office_block');
const officeBounds=new T.Box3().setFromObject(office);
const aboveOffice=officeBounds.getCenter(new T.Vector3());
aboveOffice.y=officeBounds.max.y+.5;
const roofRay=new T.Raycaster(aboveOffice,new T.Vector3(0,-1,0),0,1);
assert.equal(roofRay.intersectObject(office,false).length,0,'Office walls must not retain a top face');
assert.ok(roofRay.intersectObject(scene.getObjectByName('office_ceiling'),false).length>0,'The office ceiling should be available when the roof is shown');
console.log('Scheme B full view, cutaway and visibility toggles verified.');
