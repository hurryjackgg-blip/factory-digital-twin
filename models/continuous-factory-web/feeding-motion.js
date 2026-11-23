// One rigid arm chain, a flange-mounted vertical slide and a physical two-jaw tool.
// The slide reaches through the loading openings; the arm stays above the frames.
export function createFeedingMotion(T,model){
 const shaft=model.getObjectByName('Flow_AX001'),carrier=model.getObjectByName('Magazine_Carrier_14');
 const arm=model.getObjectByName('六轴机械手装配体'),wrist=model.getObjectByName('CHX3_J6_WRIST');
 const joints=['CHX3_J1_AZIMUTH','CHX3_J2_BOOM','CHX3_J3_FOREARM'].map(n=>model.getObjectByName(n));
 if(!shaft||!carrier||!arm||!wrist||joints.some(j=>!j))return null;
 // A real floor-mounted pedestal raises the sweep above the machine frames.
 arm.position.add(new T.Vector3(0,.5,-.6));model.updateMatrixWorld(true);
 const axes=joints.map(j=>{const a=j.userData.joint_axis;return new T.Vector3(a[0],a[2],-a[1]).applyQuaternion(j.getWorldQuaternion(new T.Quaternion()).invert()).normalize()});
 const rest=joints.map(j=>j.quaternion.clone());
 const flange=new T.Object3D();flange.name='Feed_Flange';wrist.add(flange);
 flange.position.copy(wrist.worldToLocal(new T.Vector3(-10.29,2.33,.86)));
 shaft.geometry.computeBoundingBox();const center=shaft.geometry.boundingBox.getCenter(new T.Vector3());
 const size=shaft.geometry.boundingBox.clone().applyMatrix4(shaft.matrixWorld).getSize(new T.Vector3());
 const steel=new T.MeshStandardMaterial({color:0x8b9aa0,metalness:.72,roughness:.34}),rubber=new T.MeshStandardMaterial({color:0x202c31,roughness:.7});
 const make=(name,size,parent,mat=steel,id='ur5')=>{const m=new T.Mesh(new T.BoxGeometry(...size),mat);m.name=name;m.userData={Equipment_ID:id,Installation_Fixture:true};parent.add(m);return m};
 const pedestal=make('上料_机械臂安装台',[1.05,.5,1.05],model);pedestal.position.set(-9.57,.25,.15);
 const initialBox=new T.Box3().setFromObject(carrier),initialShaft=shaft.localToWorld(center.clone());
 const hit=new T.Raycaster(new T.Vector3(initialShaft.x,initialBox.min.y+.2,initialShaft.z),new T.Vector3(0,-1,0),0,.3).intersectObject(carrier,true)[0];
 const pickStart=initialShaft.clone();pickStart.z+=.035;pickStart.y=(hit?.point.y??initialBox.min.y)+.042+size.y/2;
 const pickLocal=carrier.worldToLocal(pickStart.clone());
 const fixture=new T.Group();fixture.name='上料_随行承托座';carrier.add(fixture);
 make('上料_承托底座',[.19,.018,.18],fixture,steel,'cad_silo');
 for(const z of [-.06,.06])make('上料_轴件支承垫',[.06,.024,.025],fixture,rubber,'cad_silo').position.set(0,.021,z);
 // The swivel and slide provide a visible, continuous mechanical connection.
 const tool=new T.Group();tool.name='上料_法兰回转升降夹具';wrist.add(tool);
 const swivel=new T.Mesh(new T.SphereGeometry(.08,16,12),steel);swivel.name='上料_末端回转接头';swivel.userData={Equipment_ID:'ur5',Installation_Fixture:true};tool.add(swivel);
 const housing=make('上料_升降导套',[.09,.24,.09],tool);housing.position.y=-.10;
 const ram=make('上料_伸缩导杆',[.045,1,.045],tool);
 const gripper=new T.Group();gripper.name='上料_夹持器';tool.add(gripper);
 const body=make('上料_夹爪连接板',[size.x+.10,.035,.07],gripper);body.position.y=.09;
 const fingers=[-1,1].map(sign=>({m:make('上料_夹持指',[.014,.085,.035],gripper),sign}));
 const tcp=new T.Object3D();tcp.name='Feed_TCP';gripper.add(tcp);
 const entry=new T.Vector3(-9.6620502472,1.0366380215,-1.7185930051);
 const receiver=new T.Group();receiver.name='上料_入口承接座';model.add(receiver);receiver.position.copy(entry);
 // Cantilever saddle bolted to the existing inlet actuator (top Y=0.842).
 make('上料_入口安装底板',[.065,.012,.05],receiver,steel,'cad_assembly').position.y=.848-entry.y;
 make('上料_入口承接立柱',[.035,.127,.035],receiver,steel,'cad_assembly').position.y=.9175-entry.y;
 make('上料_入口承接横梁',[.05,.01,.15],receiver,steel,'cad_assembly').position.y=.986-entry.y;
 for(const z of [-.055,.055])make('上料_入口承托垫',[.06,.012,.025],receiver,rubber,'cad_assembly').position.set(0,1.003-entry.y-.006,z);
 // Keep the receiving fingers open during insertion; authored clamping starts
 // only after the feeding tool has withdrawn. These two parts have no tracks.
 const receiving=['952005p021','952005p023'].map(n=>model.getObjectByName(n)).filter(Boolean).map((o,i)=>({o,x:o.position.x,sign:i===0?-1:1}));
 const smooth=x=>{x=T.MathUtils.clamp(x,0,1);return x*x*(3-2*x)},lerp=(a,b,x)=>a.clone().lerp(b,smooth(x));
 const worldCenter=()=>shaft.localToWorld(center.clone());
 const setCenter=p=>{shaft.updateWorldMatrix(true,false);const delta=p.clone().sub(worldCenter()),origin=shaft.getWorldPosition(new T.Vector3());shaft.position.copy(shaft.parent.worldToLocal(origin.add(delta)));shaft.updateWorldMatrix(false,false)};
 let lastError=0;
 function solve(target,seed=false){
  if(seed)joints.forEach((j,i)=>j.quaternion.copy(rest[i]).multiply(new T.Quaternion().setFromAxisAngle(axes[i],[0,.7,1.5][i])));arm.updateWorldMatrix(true,true);
  for(let i=0;i<220;i++){
   for(let k=2;k>=0;k--){const j=joints[k],p=j.getWorldPosition(new T.Vector3()),axis=axes[k].clone().applyQuaternion(j.getWorldQuaternion(new T.Quaternion()));
    const v=flange.getWorldPosition(new T.Vector3()).sub(p),w=target.clone().sub(p);v.addScaledVector(axis,-v.dot(axis)).normalize();w.addScaledVector(axis,-w.dot(axis)).normalize();
    const angle=Math.atan2(axis.dot(v.clone().cross(w)),T.MathUtils.clamp(v.dot(w),-1,1));j.quaternion.multiply(new T.Quaternion().setFromAxisAngle(axes[k],angle));j.updateWorldMatrix(true,true);
   }
   if(flange.getWorldPosition(new T.Vector3()).distanceTo(target)<.00015)break;
  }
  lastError=flange.getWorldPosition(new T.Vector3()).distanceTo(target);
 }
 const finalPick=pickStart.clone().add(new T.Vector3(.254,0,0));
 function route(t,pick){
  const highPick=pick.clone().setY(1.96),highEntry=entry.clone().setY(1.96),outside=new T.Vector3(-10.85,1.96,.2);
  if(t<8)return finalPick.clone().setY(1.96);
  if(t<9)return lerp(highPick,pick,t-8);
  if(t<10)return lerp(pick,highPick,t-9);
  if(t<12.5)return lerp(highPick,outside,(t-10)/2.5);
  if(t<15)return lerp(outside,highEntry,(t-12.5)/2.5);
  if(t<16.7)return lerp(highEntry,entry,(t-15)/1.7);
  if(t<17.35)return entry.clone();
  return lerp(entry,highEntry,(t-17.35)/.65);
 }
 // Solve in path order once, keeping the elbow branch. Interpolation then gives
 // identical poses for playback, reset and backward/random timeline seeks.
 const poses=[];
 for(let i=0;i<=720;i++){const t=i/40,p=route(t,t<8?pickStart.clone().lerp(finalPick,smooth((t-2)/6)):finalPick);solve(new T.Vector3(p.x,2.28,p.z),i===0);poses.push(joints.map(j=>j.quaternion.clone()))}
 function update(t){
  receiving.forEach(({o,x,sign})=>{o.position.x=x+sign*.008*(1-smooth((t-18)/1))});
  model.updateMatrixWorld(true);
  const pick=t<8?carrier.localToWorld(pickLocal.clone()):pickStart.clone().add(new T.Vector3(.254,0,0));
  fixture.position.copy(pickLocal).add(new T.Vector3(0,-size.y/2-.033,0));
  const work=route(t,pick);
  // Constant high flange avoids sending the forearm through either machine.
  const at=Math.min(t,18)*40,lo=Math.floor(at),hi=Math.min(lo+1,720);
  joints.forEach((j,i)=>j.quaternion.copy(poses[lo][i]).slerp(poses[hi][i],at-lo));arm.updateWorldMatrix(true,true);
  lastError=flange.getWorldPosition(new T.Vector3()).distanceTo(new T.Vector3(work.x,2.28,work.z));
  tool.position.copy(flange.position);tool.quaternion.copy(wrist.getWorldQuaternion(new T.Quaternion()).invert());
  const extension=flange.getWorldPosition(new T.Vector3()).y-work.y;
  gripper.position.y=-extension;ram.position.y=-extension/2;ram.scale.y=extension;
  const closed=smooth((t-8.65)/.35)*(1-smooth((t-16.9)/.4));
  fingers.forEach(({m,sign})=>m.position.set(sign*(size.x/2+.007+.045*(1-closed)),.02,0));
  model.updateMatrixWorld(true);
  if(t<9)setCenter(pick);else if(t<16.9)setCenter(tcp.getWorldPosition(new T.Vector3()));else if(t<18)setCenter(entry);
  model.updateMatrixWorld(true);
 }
 return {update,get error(){return lastError},tcp,shaft,fixture,fingers,entry,arm,flange,tool,pedestal,joints,receiver};
}
