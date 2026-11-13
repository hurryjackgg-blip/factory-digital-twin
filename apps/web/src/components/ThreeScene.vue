<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { deviceView, equipmentBounds, fittedView, normalizeEquipment } from './modelFraming'
import { bindProcessModels } from './modelBindings'
import { createModelMotion, modelDeviceCode, type MotionDevice } from './modelMotion'
import lineModelUrl from '../../../../models/LINE_001_demo.glb?url'
import factoryHallUrl from '../../../../models/continuous-factory-web/factory-hall-active.glb?url'

const props = withDefaults(defineProps<{running:boolean;fault:boolean;lineCode?:string;merged?:boolean;compact?:boolean;selectedCode?:string;devices?:MotionDevice[];connected?:boolean}>(), { selectedCode:'', devices:()=>[], connected:false })
const emit = defineEmits<{select:[code:string];ready:[codes:string[]]}>()
const host=ref<HTMLDivElement>(), loading=ref(true), error=ref('')
let renderer:THREE.WebGLRenderer|undefined, camera:THREE.PerspectiveCamera|undefined, controls:OrbitControls|undefined
let scene:THREE.Scene|undefined, model:THREE.Object3D|undefined, bounds:THREE.Box3|undefined, selection:THREE.Box3Helper|undefined
let motion:ReturnType<typeof createModelMotion>|undefined, observer:ResizeObserver|undefined, frame=0, disposed=false, request=0, lastOutlineUpdate=0
let environment:THREE.Object3D|undefined, environmentMixer:THREE.AnimationMixer|undefined, environmentActions:THREE.AnimationAction[]=[]
const assets=new Map<string,THREE.Object3D[]>()
const environmentLightNode=/LED灯板|应急出口灯箱/
const fireSafetyNode=/灭火器|消火栓|消防|喷淋|报警/
function assetBounds(code:string){
  const box=new THREE.Box3()
  for(const asset of assets.get(code)||[])box.union(equipmentBounds(asset))
  return box
}
let preset:'overview'|'top'|'front'='overview'
let flight:{from:THREE.Vector3;to:THREE.Vector3;targetFrom:THREE.Vector3;targetTo:THREE.Vector3;start:number}|undefined

function moveCamera(next:THREE.Vector3,target:THREE.Vector3,immediate=false){
  if(!camera||!controls)return
  if(immediate||matchMedia('(prefers-reduced-motion: reduce)').matches){
    camera.position.copy(next);controls.target.copy(target);controls.update();flight=undefined
  }else flight={from:camera.position.clone(),to:next,targetFrom:controls.target.clone(),targetTo:target,start:performance.now()}
}
function setView(value:'overview'|'top'|'front'='overview',immediate=false){
  if(!camera||!controls||!bounds)return
  preset=value
  const homepageOverview=props.compact&&value==='overview'
  const directions={overview:homepageOverview?new THREE.Vector3(.45,.65,1.8):new THREE.Vector3(1,.7,1.6),top:new THREE.Vector3(0,1,.001),front:new THREE.Vector3(0,.15,1)}
  const view=fittedView(bounds,camera.aspect,camera.fov,directions[value],homepageOverview?1.1:1.25)
  camera.near=.01;camera.far=Math.max(200,view.distance*6);camera.updateProjectionMatrix()
  controls.minDistance=.5;controls.maxDistance=Math.max(view.distance*3,40)
  moveCamera(view.position,view.target,immediate)
}
function resetView(){setView('overview')}
function focusDevice(code:string){
  if(!assets.has(code)||!camera||!controls||!bounds)return false
  const box=assetBounds(code)
  if(box.isEmpty())return false
  const view=deviceView(box,bounds,camera.aspect,camera.fov)
  controls.minDistance=Math.max(.5,view.distance*.45)
  moveCamera(view.position,view.target)
  return true
}
function selectAsset(code:string){
  if(!scene)return
  if(selection){scene.remove(selection);selection.geometry.dispose();(selection.material as THREE.Material).dispose();selection=undefined}
  if(assets.has(code)){selection=new THREE.Box3Helper(assetBounds(code),new THREE.Color('#53deeb'));(selection.material as THREE.Material).depthTest=false;selection.renderOrder=10;scene.add(selection)}
}
function disposeObject(root:THREE.Object3D){
  const geometries=new Set<THREE.BufferGeometry>(),materials=new Set<THREE.Material>(),textures=new Set<THREE.Texture>()
  root.traverse(node=>{
    if(!(node instanceof THREE.Mesh||node instanceof THREE.LineSegments))return
    geometries.add(node.geometry)
    for(const material of Array.isArray(node.material)?node.material:[node.material]){
      materials.add(material)
      for(const value of Object.values(material))if(value instanceof THREE.Texture)textures.add(value)
    }
  })
  geometries.forEach(x=>x.dispose());materials.forEach(x=>x.dispose());textures.forEach(x=>x.dispose())
}
function prepareEnvironment(root:THREE.Object3D){
  root.name='CAD_FACTORY_ENVIRONMENT'
  root.updateWorldMatrix(true,true)
  const structureBounds=new THREE.Box3()
  const materialCopies=new Map<THREE.Material,THREE.Material>()
  const cloneMaterial=(material:THREE.Material,configure:(copy:THREE.Material)=>void)=>{
    let copy=materialCopies.get(material)
    if(!copy){
      copy=material.clone()
      configure(copy)
      copy.needsUpdate=true
      materialCopies.set(material,copy)
    }
    return copy
  }
  const translucent=(material:THREE.Material)=>cloneMaterial(material,copy=>{
    copy.transparent=true
    copy.opacity=Math.min(copy.opacity,.3)
    copy.depthWrite=false
  })
  const illuminated=(material:THREE.Material,exitLight:boolean)=>cloneMaterial(material,copy=>{
    if(copy instanceof THREE.MeshStandardMaterial){
      copy.emissive.set(exitLight?'#30e5ad':'#e5f3ff')
      copy.emissiveIntensity=exitLight?1.8:2.2
      copy.toneMapped=false
    }
  })
  root.traverse(node=>{
    if(!(node instanceof THREE.Mesh))return
    const layer=String(node.userData.Hall_Layer||'')
    const itemBounds=new THREE.Box3().setFromObject(node)
    const isFireSafety=fireSafetyNode.test(node.name)
    const isLighting=environmentLightNode.test(node.name)
    const isExitLight=node.name.startsWith('应急出口灯箱')
    // Keep the CAD-derived building shell and roof-level ventilation, while
    // hiding unrelated interior equipment that would overlap LINE_001. Low-level
    // extinguishers, hydrants and alarms are safety equipment and must stay visible.
    if(layer==='roof'||layer==='rooms'||layer==='storage'
        ||(layer==='services'&&itemBounds.min.y<3.35&&!isFireSafety&&!isLighting)){
      node.visible=false
      return
    }
    if(layer==='structure'&&itemBounds.max.y>4.9){
      node.visible=false
      return
    }
    if(layer==='structure')structureBounds.union(itemBounds)
    node.receiveShadow=true
    node.castShadow=layer!=='envelope'
    if(isLighting){
      node.material=Array.isArray(node.material)?node.material.map(material=>illuminated(material,isExitLight)):illuminated(node.material,isExitLight)
    }else if(layer==='envelope'){
      node.material=Array.isArray(node.material)?node.material.map(translucent):translucent(node.material)
    }
  })
  const center=structureBounds.isEmpty()?new THREE.Box3().setFromObject(root).getCenter(new THREE.Vector3()):structureBounds.getCenter(new THREE.Vector3())
  // The DWG-derived hall is in real metres. LINE_001 is normalised to a
  // 12-metre display span, so centre the same CAD shell around the line origin.
  root.position.set(-center.x,-.035,-center.z)
  root.updateWorldMatrix(true,true)
}
function loadEnvironment(){
  new GLTFLoader().load(factoryHallUrl,gltf=>{
    if(disposed){disposeObject(gltf.scene);return}
    prepareEnvironment(gltf.scene)
    environment=gltf.scene
    scene?.add(environment)
    if(gltf.animations.length){
      environmentMixer=new THREE.AnimationMixer(environment)
      environmentActions=gltf.animations.map(clip=>environmentMixer!.clipAction(clip).play())
      environmentMixer.update(0)
    }
  },undefined,error=>console.warn('外部厂房 CAD 模型加载失败',error))
}
function loadModel(){
  loading.value=true;error.value=''
  const current=++request
  new GLTFLoader().load(lineModelUrl,gltf=>{
    if(disposed||current!==request){disposeObject(gltf.scene);return}
    const framed=normalizeEquipment(gltf.scene);model=framed.root;bounds=framed.bounds
    model.traverse(node=>{
      if(/^(ground|floor)([._]|$)|^PACK_FLOOR$/i.test(node.name))node.visible=false
      if(node instanceof THREE.Mesh){node.castShadow=true;node.receiveShadow=true}
      if(!node.userData.deviceCode)return
      const code=modelDeviceCode(String(node.userData.deviceCode))
      let parent=node.parent,owner=node
      while(parent&&parent!==model){
        if(modelDeviceCode(String(parent.userData.deviceCode||''))===code)owner=parent
        parent=parent.parent
      }
      assets.set(code,[owner])
    })
    bindProcessModels(model,assets)
    motion=createModelMotion(model,gltf.animations);scene?.add(model)
    setView('overview',true);selectAsset(props.selectedCode);loading.value=false;emit('ready',[...assets.keys()])
  },undefined,()=>{if(!disposed&&current===request){loading.value=false;error.value='模型加载失败，请检查模型资源后重试'}})
}
let pointerDown={x:0,y:0}
function onPointerDown(event:PointerEvent){pointerDown={x:event.clientX,y:event.clientY}}
function onPick(event:MouseEvent){
  if(!camera||!renderer||!model||Math.hypot(event.clientX-pointerDown.x,event.clientY-pointerDown.y)>5)return
  const rect=renderer.domElement.getBoundingClientRect(),ray=new THREE.Raycaster()
  ray.setFromCamera(new THREE.Vector2((event.clientX-rect.left)/rect.width*2-1,-(event.clientY-rect.top)/rect.height*2+1),camera)
  for(const hit of ray.intersectObject(model,true)){
    let node:THREE.Object3D|null=hit.object
    while(node&&!node.userData.deviceCode)node=node.parent
    if(node){
      const deliveredCode=modelDeviceCode(String(node.userData.deviceCode))
      // Picking must resolve to the same telemetry entry as the equipment list.
      const candidates=[...assets.entries()].filter(([,nodes])=>nodes.some(asset=>{
        let parent:THREE.Object3D|null=node
        while(parent){if(parent===asset)return true;parent=parent.parent}
        return false
      })).map(([code])=>code)
      const available=candidates.filter(code=>props.devices.some(device=>device.deviceCode===code))
      emit('select',available.includes(props.selectedCode)?props.selectedCode:available[0]||deliveredCode);return
    }
  }
}
defineExpose({resetView,setView,focusDevice})
watch(()=>props.selectedCode,selectAsset)
onMounted(()=>{
  if(!host.value)return
  scene=new THREE.Scene();scene.background=new THREE.Color('#0a1420');camera=new THREE.PerspectiveCamera(38,1,.01,300)
  try{renderer=new THREE.WebGLRenderer({antialias:true,powerPreference:'high-performance'})}
  catch{loading.value=false;error.value='当前浏览器无法创建三维视图，请启用 WebGL 或更换浏览器';return}
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap
  renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.25
  host.value.appendChild(renderer.domElement)
  controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.dampingFactor=.07;controls.maxPolarAngle=Math.PI/2.02
  controls.addEventListener('start',()=>{flight=undefined})
  camera.position.set(12,9,15);controls.target.set(0,1,0)
  scene.add(new THREE.HemisphereLight('#eaf6ff','#71849a',2.6))
  const key=new THREE.DirectionalLight('#fff4e3',3.5);key.position.set(4,12,8);key.castShadow=true
  key.shadow.mapSize.set(2048,2048);key.shadow.camera.left=-15;key.shadow.camera.right=15;key.shadow.camera.top=15;key.shadow.camera.bottom=-15;key.shadow.normalBias=.025
  scene.add(key)
  const rim=new THREE.DirectionalLight('#69c9ff',1.8);rim.position.set(-8,6,-7);scene.add(rim)
  const floor=new THREE.Mesh(new THREE.PlaneGeometry(80,80),new THREE.MeshStandardMaterial({color:'#172638',metalness:.3,roughness:.72}))
  floor.rotation.x=-Math.PI/2;floor.position.y=-.025;floor.receiveShadow=true;scene.add(floor)
  const grid=new THREE.GridHelper(80,80,'#38556c','#25394c');grid.position.y=-.02;grid.material.transparent=true;grid.material.opacity=.4;scene.add(grid)
  renderer.domElement.addEventListener('pointerdown',onPointerDown);renderer.domElement.addEventListener('click',onPick)
  loadEnvironment()
  observer=new ResizeObserver(()=>{
    if(!host.value||!renderer||!camera)return
    const width=Math.max(host.value.clientWidth,1),height=Math.max(host.value.clientHeight,1)
    camera.aspect=width/height;camera.updateProjectionMatrix();renderer.setSize(width,height,false)
    if(bounds)setView(preset,true)
  });observer.observe(host.value);loadModel()
  const clock=new THREE.Clock()
  const animate=()=>{
    if(disposed)return
    frame=requestAnimationFrame(animate)
    const delta=Math.min(clock.getDelta(),.05)
    motion?.update(delta,props.devices,props.connected)
    environmentMixer?.update(delta*(props.running&&!props.fault?1:0))
    if(flight&&camera&&controls){
      const t=Math.min(1,(performance.now()-flight.start)/700),ease=t*t*(3-2*t)
      camera.position.lerpVectors(flight.from,flight.to,ease);controls.target.lerpVectors(flight.targetFrom,flight.targetTo,ease)
      if(t===1)flight=undefined
    }
    if(selection&&assets.has(props.selectedCode)&&performance.now()-lastOutlineUpdate>100){selection.box.copy(assetBounds(props.selectedCode));lastOutlineUpdate=performance.now()}
    controls?.update();renderer?.render(scene!,camera!)
  };animate()
})
onUnmounted(()=>{
  disposed=true;cancelAnimationFrame(frame);observer?.disconnect();motion?.dispose()
  environmentMixer?.stopAllAction();environmentMixer?.uncacheRoot(environment!);environmentActions=[]
  controls?.dispose()
  if(scene)disposeObject(scene)
  renderer?.domElement.removeEventListener('pointerdown',onPointerDown);renderer?.domElement.removeEventListener('click',onPick)
  renderer?.dispose();renderer?.domElement.remove();assets.clear()
})
</script>
<template>
  <div ref="host" class="three-host" :aria-busy="loading" aria-label="精密机电连续制造线三维交互视图">
    <div v-if="loading||error" class="scene-message" role="status"><i v-if="loading" class="scene-spinner"></i><b>{{error||'正在构建数字产线'}}</b><span v-if="loading">加载模型、材质与设备动画</span><button v-if="error&&renderer" class="btn" @click="loadModel">重新加载模型</button></div>
  </div>
</template>
<style scoped>
.three-host{position:relative;width:100%;height:100%;min-height:0;overflow:hidden;cursor:grab}
.three-host:active{cursor:grabbing}
.three-host :deep(canvas){position:absolute;inset:0;display:block;width:100%;height:100%}
.scene-message{position:absolute;inset:0;z-index:2;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:14px;background:radial-gradient(ellipse at center,#162a3e,#0a1420);color:var(--ink);font-size:14px;cursor:default}.scene-message span{font-size:12px;color:var(--muted)}.scene-spinner{width:32px;height:32px;border:2px solid #2d465a;border-top-color:var(--teal);border-radius:50%;animation:load 1s linear infinite}@keyframes load{to{transform:rotate(360deg)}}
</style>



