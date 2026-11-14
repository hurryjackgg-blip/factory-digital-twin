<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { fittedView, normalizeEquipment } from './modelFraming'
import { createModelMotion, modelAssetCode, modelDeviceCode, type MotionDevice } from './modelMotion'
const props=withDefaults(defineProps<{running:boolean;fault:boolean;lineCode?:string;merged?:boolean;selectedCode?:string;devices?:MotionDevice[];connected?:boolean;showLabels?:boolean}>(),{lineCode:'LINE_001',merged:false,selectedCode:'',devices:()=>[],connected:false,showLabels:true})
const emit=defineEmits<{select:[deviceCode:string]}>();const host=ref<HTMLDivElement>();let renderer:THREE.WebGLRenderer|undefined,camera:THREE.PerspectiveCamera|undefined,controls:OrbitControls|undefined,frame=0,observer:ResizeObserver|undefined
const rollers:THREE.Mesh[]=[];const products:THREE.Group[]=[];const robotJoints:THREE.Group[]=[];const pressJoints:THREE.Group[]=[];const statusMaterials:THREE.MeshStandardMaterial[]=[];let selectedOutline:THREE.BoxHelper|undefined
let modelRoot:THREE.Object3D|undefined
let modelBounds:THREE.Box3|undefined
let modelFog:THREE.Fog|undefined
let modelMotion:ReturnType<typeof createModelMotion>|undefined
let disposed=false
type SceneLabel={modelCode:string;deviceCode:string;name:string;status:string;x:number;y:number;flip:boolean}
const labels=ref<SceneLabel[]>([])
let labelAnchors:{modelCode:string;deviceCode:string;anchor:THREE.Vector3}[]=[]
let labelClock=0
const STATUS_TEXT:Record<string,string>={RUNNING:'运行中',STOPPED:'已停止',FAULT:'故障',ALARM:'报警',INTERLOCK:'联锁',OFFLINE:'离线'}
function buildLabelAnchors(root:THREE.Object3D){
  labelAnchors=[];const seen=new Set<string>()
  root.traverse(node=>{
    const code=String(node.userData?.deviceCode||'')
    if(!code||seen.has(code))return
    if(node.parent&&String(node.parent.userData?.deviceCode||'')===code)return
    const box=new THREE.Box3().setFromObject(node)
    if(box.isEmpty())return
    const size=box.getSize(new THREE.Vector3()),assetCode=modelAssetCode(code)
    const bias:Record<string,[number,number]>={FEEDER_001:[.22,.95],CONVEYOR_001:[.32,.58],MOTOR_001:[.5,.9],PRESS_001:[.5,.95],VISION_001:[.5,.9],PLC_001:[.5,.9]}
    const [bx,by]=bias[assetCode]||[.5,.9]
    seen.add(code)
    labelAnchors.push({modelCode:assetCode,deviceCode:code,anchor:new THREE.Vector3(box.min.x+size.x*bx,box.min.y+size.y*by,box.min.z+size.z*.5)})
  })
}
function updateLabels(){
  if(!camera||!host.value)return
  if(!props.showLabels){if(labels.value.length)labels.value=[];return}
  if(!labelAnchors.length){if(labels.value.length)labels.value=[];return}
  const width=host.value.clientWidth,height=host.value.clientHeight
  if(width<1||height<1)return
  const devices=new Map(props.devices.map(device=>[device.deviceCode,device]))
  const next:SceneLabel[]=[]
  for(const item of labelAnchors){
    const device=devices.get(item.deviceCode)
    const projected=item.anchor.clone().project(camera)
    if(projected.z>1||projected.z<-1)continue
    const x=(projected.x*.5+.5)*width,y=(-projected.y*.5+.5)*height
    if(x<-30||x>width+30||y<-30||y>height+30)continue
    next.push({modelCode:item.modelCode,deviceCode:item.deviceCode,name:device?.deviceName||item.modelCode,status:device?.status||'OFFLINE',x,y,flip:x>width*.62})
  }
  // 简单纵向避让：标签密集时依次下移，避免互相遮挡。
  const bodyWidth=(name:string)=>Math.max(92,Math.min(168,30+name.length*11))
  const rectOf=(label:SceneLabel)=>({x1:label.flip?label.x-25-bodyWidth(label.name):label.x+25,x2:label.flip?label.x-25:label.x+25+bodyWidth(label.name),y1:label.y-20,y2:label.y+15})
  const overlaps=(a:ReturnType<typeof rectOf>,b:ReturnType<typeof rectOf>)=>a.x1<b.x2+6&&a.x2>b.x1-6&&a.y1<b.y2+4&&a.y2>b.y1-4
  const placed:ReturnType<typeof rectOf>[]=[]
  next.sort((a,b)=>a.x-b.x)
  for(const label of next){
    let attempt=0
    while(attempt<5&&placed.some(rect=>overlaps(rectOf(label),rect))){label.y+=36;attempt++}
    if(label.y>height-24)label.y-=36*attempt
    placed.push(rectOf(label))
  }
  labels.value=next
}
const metal=(color:string,metalness=.65,roughness=.32)=>new THREE.MeshStandardMaterial({color,metalness,roughness});const painted=(color:string)=>new THREE.MeshStandardMaterial({color,metalness:.35,roughness:.45})
function mesh(geometry:THREE.BufferGeometry,material:THREE.Material,position:[number,number,number],name=''){const item=new THREE.Mesh(geometry,material);item.position.set(...position);item.name=name;item.castShadow=true;item.receiveShadow=true;return item}
function box(size:[number,number,number],position:[number,number,number],material:THREE.Material,name=''){return mesh(new THREE.BoxGeometry(...size),material,position,name)}
function cylinder(radius:number,length:number,position:[number,number,number],material:THREE.Material,rotation:[number,number,number]=[0,0,0],name=''){const item=mesh(new THREE.CylinderGeometry(radius,radius,length,24),material,position,name);item.rotation.set(...rotation);return item}
function nameGroup(group:THREE.Object3D,code:string){group.userData.deviceCode=code;group.traverse(child=>child.userData.deviceCode=code);return group}
function suffix(){return props.lineCode.slice(-3)}
function createConveyor(scene:THREE.Scene){const line=props.lineCode,group=new THREE.Group(),steel=metal(line==='LINE_002'?'#87949b':line==='LINE_003'?'#4d8b96':'#637780'),dark=metal('#27383e'),belt=painted(line==='LINE_002'?'#34434a':line==='LINE_003'?'#1d505b':'#26363b');group.add(box([10.5,.18,2.25],[0,1.35,0],belt));for(const z of [-1.18,1.18])group.add(box([10.8,.16,.12],[0,1.66,z],steel));for(let i=0;i<22;i++){const roller=cylinder(line==='LINE_003' ? .14 : .12,2.05,[-5+i*.48,1.55,0],steel,[Math.PI/2,0,0]);rollers.push(roller);group.add(roller)}for(const x of [-4.7,-2.4,0,2.4,4.7])for(const z of [-.94,.94]){group.add(box([.16,1.3,.16],[x,.65,z],steel));group.add(box([.55,.12,.3],[x,.05,z],dark))}for(const z of [-1.33,1.33]){group.add(box([10.8,.08,.08],[0,2.35,z],metal(line==='LINE_003'?'#4aa6aa':'#d7b83f')));for(const x of [-5,-2.5,0,2.5,5])group.add(box([.07,1.35,.07],[x,1.75,z],metal(line==='LINE_003'?'#4aa6aa':'#d7b83f')))}if(line==='LINE_002'){for(const x of [-2.8,0,2.8])group.add(box([.32,.14,2.7],[x,1.83,0],metal('#c5d0d3')))}if(line==='LINE_003'){for(const x of [-3.8,-1.2,1.4,4])group.add(box([.12,.28,2.5],[x,1.75,0],painted('#2b727c')))}nameGroup(group,`CONVEYOR_${suffix()}`);scene.add(group)}
function createMotor(scene:THREE.Scene){const line=props.lineCode,body=painted(line==='LINE_002'?'#287aa1':line==='LINE_003'?'#d08a2e':'#1a7c78'),rib=metal(line==='LINE_002'?'#1b4f6b':line==='LINE_003'?'#80531f':'#174f51'),shaft=metal('#b6c2c6'),group=new THREE.Group();group.add(cylinder(.62,1.45,[5.75,1.15,0],body,[0,0,Math.PI/2]));for(let i=-3;i<=3;i++)group.add(cylinder(.7,.07,[5.75+i*.17,1.15,0],rib,[0,0,Math.PI/2]));group.add(cylinder(.24,.75,[4.68,1.15,0],shaft,[0,0,Math.PI/2]));group.add(box([1.35,.22,1.12],[5.75,.47,0],metal('#40545b')));group.add(box([.7,.5,.72],[5.75,1.83,0],painted(line==='LINE_003'?'#7d5725':'#315a60')));statusMaterials.push(body as THREE.MeshStandardMaterial);nameGroup(group,`MOTOR_${suffix()}`);scene.add(group)}
function createFeeder(scene:THREE.Scene){const line=props.lineCode,group=new THREE.Group(),steel=metal('#7b8d94'),panel=painted(line==='LINE_002'?'#d7e1e5':line==='LINE_003'?'#5f9ea4':'#e1e6e7');if(line==='LINE_003'){group.add(cylinder(1.25,.45,[-6.4,2.2,0],metal('#376e78'),[0,0,0]));group.add(cylinder(1.05,.9,[-6.4,2.75,0],panel));group.add(box([1.35,1.05,1.35],[-6.4,1.35,0],steel))}else{const hopper=new THREE.Mesh(new THREE.CylinderGeometry(1.35,.58,1.8,4),panel);hopper.position.set(-6.4,3.3,0);hopper.rotation.y=Math.PI/4;hopper.castShadow=true;group.add(hopper);group.add(box([1.2,1.55,1.2],[-6.4,1.65,0],steel))}group.add(box([1.6,.22,1.6],[-6.4,.78,0],metal('#34474e')));group.add(cylinder(.32,1.3,[-5.65,1.95,0],metal('#a9b6bb'),[0,0,Math.PI/2]));nameGroup(group,`FEEDER_${suffix()}`);scene.add(group)}
function createVisionStation(scene:THREE.Scene){const group=new THREE.Group(),panel=painted('#dce4e6'),glass=new THREE.MeshPhysicalMaterial({color:'#73b9c1',transparent:true,opacity:.28,roughness:.15,metalness:.05});for(const x of [-1.4,1.4])group.add(box([.18,2.8,.18],[x,3.05,0],panel));group.add(box([3,.25,2.8],[0,4.4,0],panel));group.add(box([3,.18,.18],[0,2.45,-1.3],panel));group.add(box([3,.18,.18],[0,2.45,1.3],panel));group.add(box([2.6,1.45,.05],[0,3.55,-1.31],glass));group.add(box([.68,.48,.62],[0,4.05,0],painted('#253e49')));group.add(cylinder(.15,.25,[0,3.72,0],metal('#63bcd0')));for(const x of [-.85,0,.85])group.add(cylinder(.09,.2,[x,4.58,-1.0],painted(x===0?'#55ce9d':'#f0b84d'),[Math.PI/2,0,0]));nameGroup(group,`VISION_${suffix()}`);scene.add(group)}
function createWeighStation(scene:THREE.Scene){const group=new THREE.Group(),steel=metal('#b5c2c6'),blue=painted('#2d7fa3');group.add(box([2.8,.18,2.5],[-.2,2.25,0],steel));group.add(box([2.4,.25,2.15],[-.2,1.95,0],blue));for(const x of [-.85,.45])group.add(cylinder(.18,.35,[x,2.48,0],metal('#d5a83b'),[Math.PI/2,0,0]));group.add(box([.55,.75,.18],[1.25,2.6,-.95],painted('#263e47')));nameGroup(group,`WEIGH_${suffix()}`);scene.add(group)}
function createEmbossingStation(scene:THREE.Scene){
  const group=new THREE.Group(), frame=metal('#50636a'), accent=painted('#0f8989'), safety=painted('#d8b435');
  group.position.set(-2.7,0,0);
  for(const x of [-1.1,1.1]) group.add(box([.18,3.3,.18],[x,1.9,0],frame));
  group.add(box([2.35,.24,.24],[0,3.52,0],frame));
  group.add(box([1.75,.28,1.8],[0,3.24,0],accent));
  const ram=new THREE.Group(); ram.position.set(0,2.78,0); ram.add(box([1.35,.55,1.55],[0,0,0],metal('#9eacb1'))); ram.add(box([.72,1.1,.86],[0,-.72,0],painted('#263c43'))); group.add(ram); pressJoints.push(ram);
  for(const z of [-1.35,1.35]) group.add(box([2.8,.08,.08],[0,2.15,z],safety));
  nameGroup(group,'ROBOT_001'); scene.add(group);
}
function createSortingCell(scene:THREE.Scene){
  const weigh=new THREE.Group(); weigh.position.set(1.15,0,-1.75); weigh.add(box([1.9,.16,1.35],[0,.28,0],metal('#aab8bd'))); weigh.add(box([1.45,.28,1.05],[0,.52,0],painted('#2f7fa2'))); weigh.add(box([1.05,.52,.65],[0,.92,0],painted('#243d47'))); nameGroup(weigh,'WEIGH_002'); scene.add(weigh);
  const sorter=new THREE.Group(); sorter.position.set(2.9,0,0); sorter.add(box([1.5,.18,2.1],[0,2.15,0],metal('#b7c3c6'))); sorter.add(box([1.2,.3,.8],[0,2.42,0],painted('#3678aa'))); sorter.add(box([.24,.8,.24],[-.42,2.95,0],metal('#526970'))); nameGroup(sorter,'SORTER_002'); scene.add(sorter);
  const packer=new THREE.Group(); packer.position.set(4.25,0,0); packer.add(box([1.35,.18,2], [0,1.62,0], metal('#aab7bc'))); packer.add(box([1.05,.85,1.45],[0,2.12,0],painted('#d7a63a'))); packer.add(box([.65,.42,1.55],[0,2.82,0],painted('#2d6f98'))); nameGroup(packer,'PACKER_002'); scene.add(packer);
}
function createSorterStation(scene:THREE.Scene){const group=new THREE.Group(),blue=painted('#3877ad'),steel=metal('#b5c2c6');group.add(box([2.4,.22,2.4],[2.5,2.25,0],blue));for(const x of [1.75,2.5,3.25])group.add(cylinder(.12,2.1,[x,2.45,0],steel,[Math.PI/2,0,0]));group.add(box([.7,1.9,.45],[2.5,3.1,-.8],painted('#e2aa2b')));nameGroup(group,`SORTER_${suffix()}`);scene.add(group)}
function createPalletizer(scene:THREE.Scene){const group=new THREE.Group(),orange=painted('#cf8d27'),blue=painted('#2f7ca0');group.position.set(3.8,0,-2.3);group.add(box([2.1,.35,2.1],[0,.35,0],blue));group.add(box([.35,3,.35],[0,1.9,0],metal('#4d6268')));group.add(box([2.1,.3,.4],[0,3.35,0],orange));group.add(cylinder(.28,.7,[0,3.65,0],metal('#34474d'),[Math.PI/2,0,0]));for(const x of [-.65,0,.65])group.add(box([.55,.18,.55],[x,.6,0],painted('#d29a35')));nameGroup(group,`PALLETIZER_${suffix()}`);scene.add(group)}
function createFlexibleCell(scene:THREE.Scene){
  const cell=new THREE.Group(), teal=painted('#2f8c92'), violet=painted('#6d5a9e'), steel=metal('#566970');
  cell.position.set(2.8,0,2.8);
  cell.add(box([4.4,.12,3.6],[0,.08,0],painted('#b9c9cb')));
  cell.add(cylinder(1.05,.22,[0,.42,0],steel));
  cell.add(cylinder(.82,.28,[0,.56,0],teal));
  for(const angle of [0,Math.PI/2,Math.PI,Math.PI*1.5]){const x=Math.cos(angle)*.65,z=Math.sin(angle)*.65;cell.add(box([.42,.24,.42],[x,.78,z],painted('#d4a338')))}
  for(const x of [-1.8,1.8]){cell.add(box([.16,2.8,.16],[x,1.5,0],steel));cell.add(box([.16,2.8,.16],[x,1.5,2.7],steel))}
  cell.add(box([3.8,.18,.22],[0,3.0,0],violet)); cell.add(box([.22,.22,3.0],[0,2.85,1.35],violet));
  cell.add(box([.55,.35,.55],[0,2.55,1.2],teal)); cell.add(cylinder(.2,.7,[0,2.15,1.2],steel,[Math.PI/2,0,0]));
  nameGroup(cell,`ROBOT_${suffix()}`); scene.add(cell);
  const vision=new THREE.Group(); vision.position.set(-2.1,0,-2.5); vision.add(box([1.9,.16,1.9],[0,.16,0],painted('#4b7f91'))); vision.add(box([.16,2.5,.16],[-.8,1.35,0],steel)); vision.add(box([.16,2.5,.16],[.8,1.35,0],steel)); vision.add(box([1.8,.18,.18],[0,2.55,0],steel)); vision.add(cylinder(.16,.3,[0,2.25,0],painted('#55ce9d'))); nameGroup(vision,`VISION_${suffix()}`); scene.add(vision);
}
function createRobot(scene:THREE.Scene){const group=new THREE.Group(),yellow=painted('#e4ad26'),joint=metal('#34464d');group.position.set(3.4,0,3);group.add(cylinder(.72,.38,[0,.35,0],joint));const base=new THREE.Group();base.position.y=.62;base.add(cylinder(.5,.55,[0,0,0],yellow));group.add(base);const shoulder=new THREE.Group();shoulder.position.set(0,.35,0);shoulder.rotation.z=-.35;shoulder.add(box([.52,2.15,.52],[0,1,0],yellow));shoulder.add(cylinder(.38,.68,[0,0,0],joint,[Math.PI/2,0,0]));base.add(shoulder);const elbow=new THREE.Group();elbow.position.set(0,2,0);elbow.rotation.z=1.05;elbow.add(box([.44,1.75,.44],[0,.82,0],yellow));elbow.add(cylinder(.34,.62,[0,0,0],joint,[Math.PI/2,0,0]));shoulder.add(elbow);const wrist=new THREE.Group();wrist.position.set(0,1.62,0);wrist.add(cylinder(.25,.55,[0,0,0],joint,[Math.PI/2,0,0]));wrist.add(box([.08,.55,.1],[-.14,.45,0],metal('#bac4c7')));wrist.add(box([.08,.55,.1],[.14,.45,0],metal('#bac4c7')));elbow.add(wrist);robotJoints.push(base,shoulder,elbow);nameGroup(group,`ROBOT_${suffix()}`);scene.add(group);const fence=painted('#e2b62f');for(const x of [1.7,5.1])for(const z of [1.7,4.5])scene.add(box([.08,2.2,.08],[x,1.1,z],fence));for(const z of [1.7,4.5])scene.add(box([3.45,.06,.06],[3.4,2.15,z],fence))}
function createCabinet(scene:THREE.Scene){const group=new THREE.Group();group.add(box([1.35,2.45,.72],[5.7,1.35,-3],painted('#d9e0e2')));group.add(box([1.1,1.4,.06],[5.7,1.55,-3.38],painted('#bac7cb')));for(let i=0;i<3;i++)group.add(cylinder(.08,.08,[5.4+i*.3,2.25,-3.44],painted(['#42aa79','#e2b13b','#d84b53'][i]),[Math.PI/2,0,0]));group.add(box([.5,.35,.06],[5.7,1.55,-3.44],painted('#24393f')));nameGroup(group,`PLC_${suffix()}`);scene.add(group)}
function createProducts(scene:THREE.Scene){for(let i=0;i<5;i++){const group=new THREE.Group();group.add(box([.72,.32,.68],[0,0,0],painted(i%2?'#d48e31':'#3d83a6')));group.add(cylinder(.16,.34,[0,.3,0],metal('#adb9bd')));group.position.set(-4.5+i*1.8,1.95,0);products.push(group);scene.add(group)}}
function loadDeliveredModel(scene:THREE.Scene, onFallback:()=>void){
  const loader=new GLTFLoader()
  loader.load('/factory_line_scene.glb',gltf=>{
    if(disposed)return
    const normalized=normalizeEquipment(gltf.scene)
    modelRoot=normalized.root
    modelBounds=normalized.bounds
    normalized.root.traverse(node=>{
      if(/^(ground|floor)([._]|$)/i.test(node.name))node.visible=false
      if(node.type === 'Mesh'){const mesh=node as THREE.Mesh;mesh.castShadow=true;mesh.receiveShadow=true}
      const extras=(node as any).userData || {}
      if(extras.deviceCode) node.userData.deviceCode=modelDeviceCode(String(extras.deviceCode))
    })
    modelMotion=createModelMotion(normalized.root,gltf.animations)
    buildLabelAnchors(normalized.root)
    scene.add(normalized.root)
    if(scene.fog instanceof THREE.Fog)modelFog=scene.fog
    resetView()
  },undefined,()=>{ if(disposed)return;console.warn('交付三维模型加载失败，使用内置预览模型'); onFallback() })
}
function resetView(){
  if(!camera||!controls)return
  if(modelBounds&&!modelBounds.isEmpty()){
    const view=fittedView(modelBounds,camera.aspect,camera.fov)
    controls.reset()
    camera.position.copy(view.position)
    controls.target.copy(view.target)
    controls.minDistance=Math.max(view.radius*.3,.1)
    controls.maxDistance=Math.max(view.distance*3,view.radius*6)
    camera.near=Math.max(view.radius/1000,.01)
    camera.far=Math.max(100,controls.maxDistance+view.radius*2)
    if(modelFog){modelFog.near=view.distance+view.radius*2;modelFog.far=controls.maxDistance+view.radius*4}
    camera.updateProjectionMatrix()
    controls.update()
    controls.saveState()
  }else{
    camera.position.set(11,8.5,12);controls.target.set(0,1.7,0);controls.update()
  }
}
defineExpose({resetView})
onMounted(()=>{if(!host.value)return;const scene=new THREE.Scene();scene.background=new THREE.Color('#e7eef5');scene.fog=new THREE.Fog('#e7eef5',20,45);camera=new THREE.PerspectiveCamera(38,1,.1,100);renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;host.value.appendChild(renderer.domElement);controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.minDistance=8;controls.maxDistance=30;controls.maxPolarAngle=Math.PI/2.05;resetView();scene.add(new THREE.HemisphereLight('#f7fbff','#50666c',2.1));const sun=new THREE.DirectionalLight('#fff7e6',4.2);sun.position.set(-8,14,8);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);scene.add(sun);const floor=mesh(new THREE.PlaneGeometry(34,24),new THREE.MeshStandardMaterial({color:'#d2dbe4',roughness:.8}),[0,0,0]);floor.rotation.x=-Math.PI/2;scene.add(floor);const grid=new THREE.GridHelper(34,34,'#9dafbd','#c5d0da');grid.position.y=.006;scene.add(grid);loadDeliveredModel(scene,()=>{createConveyor(scene);createMotor(scene);createFeeder(scene);if(props.merged){createEmbossingStation(scene);createVisionStation(scene);createSortingCell(scene)}else if(props.lineCode==='LINE_001'){createVisionStation(scene);createRobot(scene)}else if(props.lineCode==='LINE_002'){createWeighStation(scene);createSorterStation(scene)}else {createFlexibleCell(scene)}createCabinet(scene);createProducts(scene)});const raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();renderer.domElement.addEventListener('click',event=>{const rect=renderer!.domElement.getBoundingClientRect();pointer.set((event.clientX-rect.left)/rect.width*2-1,-(event.clientY-rect.top)/rect.height*2+1);raycaster.setFromCamera(pointer,camera!);const hit=raycaster.intersectObjects(scene.children,true).find(item=>{let obj:THREE.Object3D|null=item.object;while(obj){if(obj.userData.deviceCode)return true;obj=obj.parent}return false});if(hit){let obj:THREE.Object3D|null=hit.object;while(obj&&!obj.userData.deviceCode)obj=obj.parent;if(obj){emit('select',obj.userData.deviceCode);if(selectedOutline)scene.remove(selectedOutline);selectedOutline=new THREE.BoxHelper(obj,'#00a6a6');scene.add(selectedOutline)}}});const resize=()=>{if(!host.value||!renderer||!camera)return;const width=Math.max(host.value.clientWidth,1),height=Math.max(host.value.clientHeight,1);camera.aspect=width/height;camera.updateProjectionMatrix();renderer.setSize(width,height,false);if(modelBounds)resetView()};observer=new ResizeObserver(resize);observer.observe(host.value);resize();const clock=new THREE.Clock();const animate=()=>{frame=requestAnimationFrame(animate);const d=Math.min(clock.getDelta(),.04),t=clock.elapsedTime;modelMotion?.update(d,props.devices,props.connected);if(!modelMotion&&props.connected&&props.running&&!props.fault){rollers.forEach(r=>r.rotation.z-=d*5);products.forEach(p=>{p.position.x+=d*.9;if(p.position.x>4.7)p.position.x=-4.7});if(robotJoints[0])robotJoints[0].rotation.y=Math.sin(t*.6)*.3;if(robotJoints[2])robotJoints[2].rotation.z=1.05+Math.sin(t*.8)*.12;pressJoints.forEach((ram,i)=>ram.position.y=2.78+Math.sin(t*2.4+i)*.18)}statusMaterials.forEach(m=>m.color.set(props.fault?'#b92f3d':props.running?'#1a7c78':'#67787d'));selectedOutline?.update();controls?.update();if(t-labelClock>.12){labelClock=t;updateLabels()}renderer!.render(scene,camera!)};animate()})
watch(()=>props.selectedCode,()=>selectedOutline?.update());onUnmounted(()=>{disposed=true;cancelAnimationFrame(frame);observer?.disconnect();modelMotion?.dispose();controls?.dispose();renderer?.dispose();renderer?.domElement.remove()})
</script>
<template>
  <div ref="host" class="three-host">
    <div v-if="showLabels" class="asset-tags">
      <button
        v-for="tag in labels"
        :key="tag.modelCode"
        type="button"
        :class="['asset-tag', tag.status, { active: tag.deviceCode === selectedCode, flip: tag.flip }]"
        :style="{ transform: tag.flip ? `translate3d(${tag.x + 5}px,${tag.y - 5}px,0) translateX(-100%)` : `translate3d(${tag.x - 5}px,${tag.y - 5}px,0)` }"
        @click.stop="emit('select', tag.deviceCode)"
      >
        <span class="asset-dot"></span>
        <span class="asset-line"></span>
        <span class="asset-body">
          <b>{{ tag.name }}</b>
          <small>{{ STATUS_TEXT[tag.status] || tag.status }} · {{ tag.modelCode }}</small>
        </span>
      </button>
    </div>
  </div>
</template>
<style scoped>
.three-host{position:relative;width:100%;height:100%;min-height:430px;overflow:hidden;cursor:grab}
.three-host:active{cursor:grabbing}
/* setSize(..., false) only sizes the drawing buffer. Keep CSS size independent
   of devicePixelRatio, and keep the canvas out of the host's layout sizing. */
.three-host :deep(canvas){position:absolute;inset:0;display:block;width:100%;height:100%}
.asset-tags{position:absolute;inset:0;z-index:3;pointer-events:none;overflow:hidden}
.asset-tag{position:absolute;left:0;top:0;display:flex;align-items:center;padding:0;border:0;background:transparent;cursor:pointer;pointer-events:auto;filter:drop-shadow(0 6px 14px rgba(9,38,44,.14));transition:opacity .18s ease}
.asset-tag.flip{flex-direction:row-reverse}
.asset-dot{width:9px;height:9px;flex:none;border-radius:50%;background:#12a07c;border:2px solid #fff;box-shadow:0 0 0 3px rgba(18,160,124,.18)}
.asset-line{width:20px;height:1px;flex:none;background:linear-gradient(90deg,rgba(11,139,140,.6),rgba(11,139,140,.08))}
.asset-tag.flip .asset-line{background:linear-gradient(270deg,rgba(11,139,140,.6),rgba(11,139,140,.08))}
.asset-body{display:flex;flex-direction:column;gap:1px;padding:4px 9px;border-radius:9px;background:rgba(255,255,255,.88);border:1px solid rgba(255,255,255,.92);box-shadow:0 1px 0 rgba(255,255,255,.8) inset;backdrop-filter:blur(10px) saturate(1.1);-webkit-backdrop-filter:blur(10px) saturate(1.1);white-space:nowrap;transition:border-color .18s ease,box-shadow .18s ease}
.asset-body b{font-size:10.5px;font-weight:650;color:#102a33;line-height:1.35}
.asset-body small{font:9px var(--font-mono);color:#71858e;line-height:1.3}
.asset-tag:hover .asset-body{border-color:rgba(11,139,140,.42)}
.asset-tag.active .asset-body{border-color:rgba(11,139,140,.65);box-shadow:0 0 0 2px rgba(11,139,140,.16)}
.asset-tag.FAULT .asset-dot,.asset-tag.ALARM .asset-dot,.asset-tag.INTERLOCK .asset-dot{background:#cd4250;box-shadow:0 0 0 3px rgba(205,66,80,.18)}
.asset-tag.STOPPED .asset-dot{background:#bd7c16;box-shadow:0 0 0 3px rgba(189,124,22,.18)}
.asset-tag.OFFLINE .asset-dot{background:#98a7ae;box-shadow:0 0 0 3px rgba(152,167,174,.16)}
.asset-tag.FAULT .asset-body small,.asset-tag.ALARM .asset-body small,.asset-tag.INTERLOCK .asset-body small{color:#b93b48}
@media(max-width:900px){.asset-tags{display:none}}
</style>



