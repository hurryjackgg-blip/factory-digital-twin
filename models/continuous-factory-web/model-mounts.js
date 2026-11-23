// Installation details missing from the delivered demonstration meshes.
// Keep them in the same equipment groups as the parts they support.
export function fitEquipmentMounts(T, root) {
 if(root.userData.equipmentMounts)return;
 root.userData.equipmentMounts=true;
 root.updateMatrixWorld(true);
 const steel=new T.MeshStandardMaterial({color:0x81949c,metalness:.78,roughness:.32});
 const painted=new T.MeshStandardMaterial({color:0x245766,metalness:.45,roughness:.48});
 const add=(name,geometry,position,id,material=steel,parent=root)=>{
  const mesh=new T.Mesh(geometry,material);mesh.name=name;
  mesh.userData={Equipment_ID:id,Asset_Origin:'项目补建 / 安装连接修正',Installation_Fixture:true};
  mesh.position.copy(position);parent.add(mesh);return mesh;
 };
 const box=(name,p,size,id,material)=>add(name,new T.BoxGeometry(...size),new T.Vector3(...p),id,material);
 const rod=(name,a,b,r,id)=>{
  a=new T.Vector3(...a);b=new T.Vector3(...b);const d=b.clone().sub(a);if(d.lengthSq()<1e-12)return;
  const mesh=add(name,new T.CylinderGeometry(r,r,d.length(),16),a.clone().add(b).multiplyScalar(.5),id);
  mesh.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),d.normalize());return mesh;
 };
 // The high return branch stopped above and to the side of the source tank.
 // Route it to the top nozzle, leaving the adjacent vent unobstructed.
 const tankReturn=[[-4.58,1.15,1.499],[-4.144,1.15,1.499],[-4.144,1.15,1.7009],[-4.144,1.057,1.7009]];
 const water=root.getObjectByName('工艺管路_·_horizontal_return')?.material||painted;
 for(let i=1;i<tankReturn.length;i++){
  const link=rod('储液回液_连接管_'+i,tankReturn[i-1],tankReturn[i],.016,'utilities');link.material=water;
 }
 for(const p of tankReturn.slice(1,-1))add('储液回液_弯头',new T.SphereGeometry(.016,16,12),new T.Vector3(...p),'utilities',water);
 rod('储液回液_接管法兰',[-4.144,1.054,1.7009],[-4.144,1.072,1.7009],.048,'utilities');
 rod('储液回液_法兰短节',[-4.144,1.065,1.7009],[-4.144,1.10,1.7009],.024,'utilities');
 // Raycast the source CAD, rather than using its overall bounding box: a lamp
 // over a gap between two pumps needs a bracket reaching an actual casing.
 for(const name of ['Boost_Status','Circulation_Status','Horizontal_Status','Tank_Status']){
  const lamp=root.getObjectByName(name),base=root.getObjectByName(name+'_·_状态座');
  if(!lamp||!base)continue;
  const id=lamp.userData.Equipment_ID,p=lamp.getWorldPosition(new T.Vector3()),cad=[];
  root.traverse(o=>{
   if(!o.isMesh||o.userData.Installation_Fixture)return;
   for(let a=o;a&&a!==root;a=a.parent){
    if(a.userData.CAD_Name){if(a.userData.Equipment_ID===id||a.name===id.replace(/^_/,''))cad.push(o);break;}
   }
  });
  const hits=[];
  for(const dx of [0,-.1,.1,-.2,.2])for(const dz of [0,-.1,.1,-.2,.2]){
   const ray=new T.Raycaster(new T.Vector3(p.x+dx,p.y-.015,p.z+dz),new T.Vector3(0,-1,0),0,1.5);
   const hit=ray.intersectObjects(cad,false)[0];
   if(hit)hits.push({point:hit.point,cost:hit.distance+Math.hypot(dx,dz)});
  }
  hits.sort((a,b)=>a.cost-b.cost);if(!hits.length)continue;
  const a=hits[0].point,y=new T.Box3().setFromObject(base).min.y;
  box(name+'_安装脚',[a.x,a.y+.004,a.z],[.07,.018,.065],id);
  rod(name+'_安装立杆',[a.x,a.y,a.z],[a.x,y+.004,a.z],.012,id);
  if(Math.hypot(a.x-p.x,a.z-p.z)>.01)rod(name+'_偏置支臂',[a.x,y,a.z],[p.x,y,p.z],.012,id);
  box(name+'_底座托板',[p.x,y,p.z],[.084,.012,.084],id,painted);
 }
 // V2 was placed above the sloping supply pipe. Install the complete valve
 // on its straight section; preserve the authored handle rotation track.
 const v2=root.getObjectByName('V2_·_阀体'),handle=root.getObjectByName('Valve_2');
 if(v2&&handle){
  const offset=new T.Vector3(.55,.38,3.12).sub(v2.position);
  v2.position.add(offset);handle.position.add(offset);
 }
 for(let i=1;i<=4;i++){
  const body=root.getObjectByName(`V${i}_·_阀体`),handle=root.getObjectByName(`Valve_${i}`);
  if(!body||!handle)continue;
  const p=body.getWorldPosition(new T.Vector3()),h=handle.getWorldPosition(new T.Vector3());
  rod(`V${i}_阀杆`,[p.x,p.y,p.z],[h.x,h.y,h.z],.011,'utilities');
  box(`V${i}_阀杆压盖`,[p.x,p.y+.031,p.z],[.032,.018,.032],'utilities');
 }
 // Connect the gauge stems to the pipe centre lines, with visible threaded
 // take-offs. Their old stems were also assigned to a different equipment ID.
 const gauges=[
  {x:.91,y:.56,z:2.46,pipe:[.91,.1623,2.46]},
  {x:-4.64,y:1.45,z:-2.624,pipe:[-4.64,1.35,-2.624]},
  {x:3.3,y:1.12,z:.58,pipe:[3.3,.56,.71]},
  {x:.7,y:.68,z:-2.78,pipe:[.95,.2809,-2.78]},
 ];
 gauges.forEach((p,i)=>{
  const old=root.getObjectByName('仪表_·_压力导压管'+(i?String(i).padStart(3,'0'):''));
  old?.removeFromParent();
  const bottom=p.y-.058;
  rod(`PI${i+1}_导压立管`,p.pipe,[p.pipe[0],bottom,p.pipe[2]],.007,'utilities');
  rod(`PI${i+1}_仪表接管`,[p.pipe[0],bottom,p.pipe[2]],[p.x,bottom,p.z],.007,'utilities');
  rod(`PI${i+1}_螺纹接头`,[p.x,p.y-.075,p.z],[p.x,p.y-.046,p.z],.014,'utilities');
 });
 const flowMaterial=new T.MeshStandardMaterial({color:0x77ffe1,emissive:0x269d88,emissiveIntensity:.65,roughness:.55});
 const arrows=[];
 root.traverse(o=>{
  if(!o.isMesh||!/^Flow_(circulation|circulation_return|horizontal_feed|horizontal_return|pressure|return|supply)_\d+$/.test(o.name))return;
  const key=o.name.replace(/^Flow_/,'').replace(/_\d+$/,''),pipe=root.getObjectByName('工艺管路_·_'+key);
  if(!pipe)return;
  const a=pipe.geometry.attributes.position,points=[];
  // The source pipe has 10 unique radial vertices and a closing seam per ring.
  for(let i=0;i<a.count;i+=11){
   const c=new T.Vector3();for(let j=0;j<10;j++)c.add(new T.Vector3().fromBufferAttribute(a,i+j).applyMatrix4(pipe.matrixWorld));
   points.push(c.divideScalar(10));
  }
  o.geometry=new T.ConeGeometry(.019,.055,10);o.material=flowMaterial;
  arrows.push({mesh:o,points});
 });
 const update=()=>{
  for(const {mesh,points} of arrows){
   let best=Infinity,position,direction;
   for(let i=1;i<points.length;i++){
    const a=points[i-1],d=points[i].clone().sub(a),u=T.MathUtils.clamp(mesh.position.clone().sub(a).dot(d)/d.lengthSq(),0,1);
    const p=a.clone().addScaledVector(d,u),distance=p.distanceToSquared(mesh.position);
    if(distance<best){best=distance;position=p;direction=d;}
   }
   if(position){mesh.position.copy(position);mesh.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),direction.normalize());}
  }
 };
 update();
 root.updateMatrixWorld(true);
 return {update};
}

export function fitTransferMounts(T,root){
 const fork=root.getObjectByName('Flow_Pallet_Fork');if(!fork)return null;
 const material=new T.MeshStandardMaterial({color:0x245766,metalness:.55,roughness:.4});
 const group=new T.Group();group.name='Pallet_Fork_Installation';root.add(group);
 const make=(name,size,p)=>{
  const m=new T.Mesh(new T.BoxGeometry(...size),material);m.name=name;m.position.set(...p);
  m.userData={Equipment_ID:'process_transfer',Installation_Fixture:true,Asset_Origin:'项目补建 / 托盘叉升降安装'};
  group.add(m);return m;
 };
 make('托盘叉_独立横梁',[.10,.12,7.70],[0,3.32,0]);
 for(const z of [-3.8,3.8])make('托盘叉_轨道滑座',[.24,.08,.17],[0,3.25,z]);
 const mast=make('托盘叉_升降导柱',[.045,1,.055],[0,0,0]);
 const shoe=make('托盘叉_升降滑座',[.11,.16,.10],[0,0,0]);
 const zAxis=root.getObjectByName('Flow_Gantry_Z'),gripper=root.getObjectByName('Flow_Gripper');
 const guide=new T.Mesh(new T.BoxGeometry(.055,1,.065),material);
 guide.name='桁架Z轴_固定导向套';
 guide.userData={Equipment_ID:'process_transfer',Installation_Fixture:true,Asset_Origin:'项目补建 / Z轴固定导向'};
 root.add(guide);
 const update=()=>{
  zAxis?.updateWorldMatrix(true,false);gripper?.updateWorldMatrix(true,false);
  group.position.x=fork.position.x;
  const z=fork.position.z-.15,bottom=fork.position.y+.09;
  mast.position.set(0,(bottom+3.32)/2,z);mast.scale.y=3.32-bottom+.02;
  shoe.position.set(0,bottom,z);
  if(zAxis&&gripper){
   const b=new T.Box3().setFromObject(zAxis),p=gripper.getWorldPosition(new T.Vector3());
   guide.position.set(p.x,(b.min.y+3.04)/2,p.z);guide.scale.y=3.04-b.min.y+.025;
  }
 };
 update();return {update,root:group};
}

// This bench carries the pneumatic unit. It must remain with the equipment
// when workshop fixtures are hidden or the unit is isolated for inspection.
export function assignPneumaticWorkbench(T,root){
 const names=new Set(['检修工作台台面','检修工作台腿','检修工作台腿001','工具柜','工具抽屉','工具抽屉001','工具抽屉002','工具抽屉003']);
 root.traverse(o=>{
  if(!o.isMesh||!names.has(o.name))return;
  o.userData.Equipment_ID='cad_accessories';
  delete o.userData.Hall_Layer;
  delete o.userData.Facility_Shell;
  delete o.userData.Hide_In_Cutaway;
  o.userData.Installation_Fixture=true;
 });
 if(root.getObjectByName('气动定位_安装垫板'))return;
 const plate=new T.Mesh(new T.BoxGeometry(1.08,.02,.34),new T.MeshStandardMaterial({color:0x81949c,metalness:.7,roughness:.4}));
 plate.name='气动定位_安装垫板';plate.position.set(7,.921,2.45);
 plate.userData={Equipment_ID:'cad_accessories',Installation_Fixture:true,Asset_Origin:'项目补建 / 气动定位设备安装'};
 root.add(plate);
}
