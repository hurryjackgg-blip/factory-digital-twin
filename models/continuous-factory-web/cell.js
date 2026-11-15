import {createProcessUI} from './continuous-ui.js';
import {fitProductionHall} from './hall-layout.js';
import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
function showModelLoadError(error){
 const loading=$('loading');if(!loading)return;
 $('loadText').textContent='模型加载失败，请检查网络或模型文件后重试';
 if(!$('retryModel')){
  const retry=document.createElement('button');retry.id='retryModel';retry.textContent='重新加载';retry.style.cssText='margin-top:18px;padding:10px 18px;border:1px solid #6ce8cf;border-radius:5px;background:#0d2b32;color:#9ff8e7;cursor:pointer;font:600 14px sans-serif';
  retry.onclick=()=>location.reload();loading.append(retry);
 }
 console.error('连续工艺模型加载失败',error);
 try{window.parent.postMessage({type:'continuous-twin-error',message:'模型加载失败'},location.origin)}catch{}
}
const $=id=>document.getElementById(id),container=$('viewport'),renderer=new T.WebGLRenderer({antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));renderer.setSize(innerWidth,innerHeight);renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=.95;container.append(renderer.domElement);
const scene=new T.Scene();scene.background=new T.Color('#182a34');scene.fog=new T.Fog('#182a34',100,450);
const pmrem=new T.PMREMGenerator(renderer),room=new RoomEnvironment();scene.environment=pmrem.fromScene(room,.025).texture;scene.environmentIntensity=.6;room.dispose();pmrem.dispose();
scene.add(new T.HemisphereLight('#dce9f5','#647b89',.8));
for(const [x,y,z,power]of [[2,8,3,1.5],[-5,5,-4,.9]]){const l=new T.DirectionalLight('#eef7ff',power);l.position.set(x,y,z);scene.add(l)}
const camera=new T.PerspectiveCamera(42,innerWidth/innerHeight,.015,500),controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.minDistance=.15;controls.maxDistance=250;controls.maxPolarAngle=Math.PI*.49;
let processUI=null;
let model,mixer,duration=264,time=0,running=false,total=0,completed=0,speed=1,shell=true,wire=false,exploded=false,isolated=false,selectedKey='all',parts=[],meshes=[],facilities=[],selectedPart=null,joints={},rest={},saved=new Map(),groups=new Map(),loaded=false;
const labels={process_transfer:'30 · 桁架交接与连续物料',cad_silo:'19 · 16 工位循环料仓',cad_assembly:'20 · 封闭式自动化工位',cad_accessories:'21 · 气动定位与维护模块',cad_belt:'22 · 零件输送模块',hall_structure:'23 · 厂房柱梁结构',hall_envelope:'24 · 完整围护与门窗',hall_roof:'25 · 完整屋面与排水',hall_services:'26 · 供电通风与消防',hall_rooms:'27 · 控制配电与辅助房',hall_storage:'28 · 备件仓储与检修',hall_ground:'29 · 通道地坪与装卸区',conveyor:'01 · 输送与支撑系统',ur5:'02 · UR 协作检测',tp80_he:'03 · TP80 取放工位',inspection:'04 · 在线检测',outfeed:'05 · 横移出料',product:'06 · 电机工件与托盘',_4164922:'07 · 双泵增压机组',_4142626:'08 · 双立式循环泵',_2532586:'09 · 储液与回液单元',_4109891:'10 · 卧式泵测试台',_4164923:'11 · 立式泵吊装工件',schmalz_14_05_01_00361_b95elr09jfij2v89i0ccmte0b:'12 · 悬臂提升装置',bli100_c40_100____:'13 · 定位夹持机构',box030_63_b5:'14 · 夹具减速机',facility:'15 · 工艺与安全设施',building:'16 · 厂房结构与照明',utilities:'17 · 工艺水管路与仪表',pump_test:'18 · 立式泵测试对接台'};
const descriptions={process_transfer:'项目适配XYZ桁架与夹爪，实际CAD轴件AX-001逐站流转，与DR-001驱动件配套进入同一托盘，检测后输送分流入库。',cad_silo:'用户资料中的16工位旋转料仓：1,353个源CAD零件，保留链传动、导向、传感器、钣金和工装。总览与精细版均有分度演示，查看内部机构可隐藏检修罩板。',cad_assembly:'1,219个源CAD零件。AX-001依次经过七个实际工位，本工位夹爪、气缸与工具进给动作完成后，由桁架交给下一工位。可隐藏上罩；工序为项目适配设定。',cad_accessories:'244个源CAD零件。100–110秒接收上游AX-001，同一轴件放入项目适配V形座，双气缸与杆端接头伸出定位、保持、回位，再允许夹具交接。',cad_belt:'158个源CAD零件。接收主线终检合格的AX-001＋DR-001套件托盘；主带输送、转向台定位、推料分流、支带送入原CAD周转箱。待料阶段停止。',hall_structure:'依据R388中42×12m机修动力车间DWG，读取42m总长、12m总宽和6m主要开间，重建柱梁体系；不是结构计算成果。',hall_envelope:'四面墙体、洞口、窗框玻璃、卷帘与疏散门。采用CAD门窗表C-1 1500×1800、M-2 2400×3000、M-4 1500×2700mm等尺寸；布局按项目适配。',hall_roof:'完整屋面、女儿墙、采光窗、檐沟及雨水立管。可独立开启屋面查看，剖开模式便于观察车间内部。',hall_services:'梯式桥架及电缆、设备下引、压缩空气环网、过滤减压阀、通风管与散流器、灯具、喷淋、消火栓、灭火器、报警和排水沟。均为项目配套方案模型。',hall_rooms:'控制与质检室、低压配电柜、空压储气及干燥系统、卫生间与洗手设施；依CAD分区关系作项目适配。',hall_storage:'备件层架、周转箱、检修台、抽屉工具柜、工具挂板、分类废料桶和物料储位，保留安装件与操作空间。',hall_ground:'完整厂房地坪与散水、装卸硬化区、疏散人行道、门前横线、设备边界与排水篦子。',all:'23道连续工序：AX-001轴件经七工位、气动定位、夹持复核后与DR-001驱动件配套；主线检测后分流入库，触发同工单泵样机功能验证。264秒演示周期。',_4164922:'源CAD为双泵并联机组，接入储液—增压—立式泵测试回路；固定壳体保持静止，运行通过阀门、压力表与流向显示。',_4142626:'源CAD为两台立式管道泵，接入循环供回水管；为卧式泵测试台提供概念循环回路。',_2532586:'储液与回液单元，接入泵组供回水管路。外置液位柱和状态指示显示本地仿真状态。',_4109891:'真实CAD卧式泵作为测试对象，5—20秒执行循环测试示意；通过供回水、压力表与状态指示观察运行。',_4164923:'真实CAD立式泵随吊具完成提升、沿梁转运、落位、测试和回送。',schmalz_14_05_01_00361_b95elr09jfij2v89i0ccmte0b:'吊臂保持刚性；实际CAD小车与吊具沿梁移动，悬吊长度随工件升降。',bli100_c40_100____:'保留源CAD定位机构与减速机，添加法兰试件，3—9秒执行小行程定位夹持演示。',box030_63_b5:'定位机构的配套减速机，为夹紧机构提供驱动角色；壳体保持固定。',utilities:'供水、回水与两条测试支路，含管夹、法兰、隔离阀、压力表和流向标记。流向为解释性动画，不是CFD。',pump_test:'立式泵落位后快接头对接，22—30秒建压测试，泄压后断开，再由吊具回送。',tp80_he:'托盘停稳后，真空末端取出电机，移至侧面检测座，检测完成后取回并放回托盘。',ur5:'保留源 CAD 协作机器人与连接件，按工艺时序执行小范围扫描动作。',conveyor:'载具按工序停走；源 CAD 输送道、支撑与传动细节保留。',inspection:'末端相机与测头执行检测示意，结果用于本地演示状态显示。',outfeed:'成品到达末端后，横移滑台将载具送至接料台。',product:'电机由真实 CAD 鳍片电机与法兰等比缩放构成，托盘为按工位尺寸补建。',facility:'电控柜、传感器、线管、急停、防护设施为项目补建，源 CAD 设备保持独立。'};
const boundaries=[0,8,18,28,38,48,58,68,78,88,100,110,122,132,144,154,173,188,200,216,224,238,248,264];
function phase(t){return processUI?.phase(t)||{key:'loading',label:'准备完整工艺',state:'等待设备到齐'}}
const selection=new T.Box3Helper(new T.Box3(),0x6bd9b4);selection.visible=false;scene.add(selection);
function bounds(items){const b=new T.Box3();items.forEach(o=>b.expandByObject(o));return b}
function chooseGroup(k,focus=true){selectedKey=k;if($('inspector'))$('inspector').scrollTop=0;$('equipment').value=k;selectedPart=null;$('partName').textContent='未选择';const list=groups.get(k)||[];$('deviceName').textContent=labels[k]||'全线工艺概览';$('description').textContent=descriptions[k]||'保留真实 CAD 零部件与装配细节，可放大查看法兰、螺孔、散热筋和传动部件。';$('partCount').textContent=k==='all'?`${parts.length} 个对象`:`${list.length} 个对象`;$('origin').textContent=k==='product'?'CAD 复用 + 项目托盘':k==='facility'||k==='inspection'||k==='outfeed'||k==='building'?'项目补建':k==='all'?'真实 CAD + 项目补建':k==='utilities'||k==='pump_test'?'项目补建':'源 STEP / SolidWorks';selection.visible=false;updateUI();if($('cadDetail'))syncDetailButton();if(focus)focusItems(k==='all'?production():list)}
function production(){return parts.filter(o=>!o.userData.Hall_Layer&&!o.name.startsWith('Flow_')&&!['facility','building'].includes(o.userData.Equipment_ID)&&!o.name.includes('Template')&&!o.name.includes('Master'))}
function focusItems(items,dir=new T.Vector3(.65,.72,1)){if(!items.length)return;const b=bounds(items);if(b.isEmpty())return;const c=b.getCenter(new T.Vector3());dir.normalize();const right=new T.Vector3().crossVectors(new T.Vector3(0,1,0),dir).normalize(),up=new T.Vector3().crossVectors(dir,right),tan=Math.tan(T.MathUtils.degToRad(camera.fov/2)),small=innerWidth<700,aw=small?.90:Math.max(.45,(innerWidth-560)/innerWidth),ah=small?.40:.66;let distance=.15;for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const v=new T.Vector3(x,y,z).sub(c),depth=v.dot(dir);distance=Math.max(distance,depth+Math.abs(v.dot(right))/(tan*camera.aspect*aw),depth+Math.abs(v.dot(up))/(tan*ah))}controls.target.copy(c);camera.position.copy(c).addScaledVector(dir,distance*1.04);controls.update()}
function setCamera(target,pos){controls.target.set(...target);camera.position.set(...pos);controls.update()}
function home(){guided=false;$('guide').classList.remove('active');resetExplode();restoreVisibility();chooseGroup('all',false);focusItems(production(),new T.Vector3(.6,.78,1));}
function resetExplode(){if(!exploded)return;parts.forEach(p=>{if(saved.has(p))p.position.copy(saved.get(p))});exploded=false;$('explode').textContent='分解零件';setTime(time)}
function restoreVisibility(){isolated=false;meshes.forEach(m=>m.visible=!m.name.startsWith('Flow_')||$('flowToggle').getAttribute('aria-pressed')==='true');facilities.forEach(o=>o.visible=(o.userData.Floor_Always_Visible||shell)&&!o.userData.Shell_Default_Hidden);applyHallVisibility()}
function pause(){running=false;$('play').innerHTML='<span>▶</span> 继续运行';$('systemState').textContent='已暂停';updateUI()}
function setTime(t){time=Math.max(0,Math.min(duration-.001,t));if(mixer)mixer.setTime(time+1/24);extraMixers.forEach(m=>m.setTime((extraAssets.get('hall')?.mix===m?time%48:time)+1/24));model?.updateMatrixWorld(true);$('timeline').value=time;updateUI()}
function updateUI(){$('timeline').value=time;updateBranches();const p=phase(time);const vacuum=(time>=12&&time<19)||(time>=21&&time<28),clamped=time>=19.3&&time<20.4; $('vacuum').textContent=vacuum?'吸附中':'释放';$('clampState').textContent=clamped?'夹紧':'张开';$('probeState').textContent=time>=36&&time<40?'测量中':time>=40?'通过':'待机';$('palletState').textContent=((time<10)||(time>=29&&time<36)||(time>=40))?'输送中':'已定位';$('cycleTime').textContent=`${time.toFixed(1).padStart(4,'0')} / 264.0 s`;$('phaseLabel').textContent=p.label;$('deviceState').textContent=(running?'':'已暂停 / ')+(deviceStatus(selectedKey)||p.state);const keys=['feed','pick','nest','return','test','out'],idx=keys.indexOf(p.key);document.querySelectorAll('[data-step]').forEach(o=>{const i=keys.indexOf(o.dataset.step);o.classList.toggle('current',i===idx);o.classList.toggle('past',i<idx)});$('done').textContent=completed;$('clock').textContent=`${Math.floor(total/60).toString().padStart(2,'0')}:${Math.floor(total%60).toString().padStart(2,'0')}`;if(joints.TP80_J1){const degrees=n=>{const q=rest[n].q.clone().invert().multiply(joints[n].quaternion);return T.MathUtils.radToDeg(2*Math.atan2(q.y,q.w)).toFixed(1)},dz=Math.round((joints.TP80_Z.position.y-rest.TP80_Z.p.y)*1000);$('axisValues').innerHTML=`起始姿态偏移<br>J1 ${degrees('TP80_J1')}°　J2 ${degrees('TP80_J2')}°<br>Z ${dz} mm　R ${degrees('TP80_R')}°`};updateEquipmentTelemetry();if(selectedKey.startsWith('cad_')||selectedKey.startsWith('hall_'))updateFacilityTelemetry();processUI?.update(time,running,completed);if(selectedPart){selection.box.setFromObject(selectedPart);selection.visible=true}}
new GLTFLoader().load('./motor-production-core-flow.glb',g=>{model=g.scene;scene.add(model);const unique=new Set();model.traverse(o=>{if(o.isMesh){meshes.push(o);if(o.userData.Facility_Shell&&o.userData.Shell_Default_Hidden!==true){const b=new T.Box3().setFromObject(o);if(b.max.y<.01)o.userData.Floor_Always_Visible=true}}const eid=o.userData.Equipment_ID;if(!o.name.startsWith('Flow_')&&eid&&(o.isMesh||o.userData.CAD_Name||o.name.startsWith('Motor_')||o.name.startsWith('Carrier_'))){let p=o.parent,skip=false;while(p&&p!==model){if((p.userData.CAD_Name&&p.userData.CAD_Faces)||(p.userData.Equipment_ID==='product'&&!p.isMesh)){skip=true;break}p=p.parent}if(!skip&&!unique.has(o)){unique.add(o);parts.push(o);saved.set(o,o.position.clone());if(!groups.has(eid))groups.set(eid,[]);groups.get(eid).push(o)}}if(['TP80_J1','TP80_J2','TP80_Z','TP80_R'].includes(o.name)){joints[o.name]=o;rest[o.name]={q:o.quaternion.clone(),p:o.position.clone()}}});
// Facility shell is its exported Blender collection, or identified by explicit asset role.
model.traverse(o=>{if(o.userData.Facility_Shell===true||o.userData.Facility_Shell===1)facilities.push(o)});
for(const [key,list] of [...groups].sort((a,b)=>(labels[a[0]]||a[0]).localeCompare(labels[b[0]]||b[0]))){const opt=document.createElement('option');opt.value=key;opt.textContent=labels[key]||key;$('equipment').append(opt)}
mixer=new T.AnimationMixer(model);g.animations.forEach(clip=>mixer.clipAction(clip).play());duration=264;loaded=false;setTime(0);home();console.info('CELL_READY',JSON.stringify({parts:parts.length,meshes:meshes.length,clips:g.animations.length,equipment:[...groups.keys()]}));$('loading').remove();try{window.parent.postMessage({type:'continuous-twin-ready',parts:parts.length,equipment:[...groups.keys()]},location.origin)}catch{}for(const id of ['play','step','reset','timeline'])$(id).disabled=true;$('systemState').textContent='准备就绪';$('partCount').textContent=`${parts.length} 个对象`;loadFactoryAssets();
},e=>{if(e.total){const percent=Math.round(e.loaded/e.total*100);$('loadText').textContent=`载入精细 CAD 资产 ${percent}%`;$('loadbar').style.width=percent+'%'}},e=>showModelLoadError(e));
$('play').onclick=()=>{if(!loaded)return;if(time>=duration-.01){$('reset').click();}resetExplode();if(running){pause();return}running=true;$('play').innerHTML='<span>Ⅱ</span> 暂停产线';$('systemState').textContent='运行中';updateUI()};
$('reset').onclick=()=>{pause();resetExplode();total=0;completed=0;setTime(0);$('play').innerHTML='<span>▶</span> 启动产线';$('systemState').textContent='准备就绪'};
$('timeline').oninput=()=>{const targetTime=Number($('timeline').value);pause();resetExplode();setTime(targetTime)};
$('step').onclick=()=>{pause();resetExplode();setTime(boundaries.find(v=>v>time+.15)??0)};
$('speed').onchange=()=>speed=Number($('speed').value);
$('equipment').onchange=()=>{guided=false;$('guide').classList.remove('active');resetExplode();restoreVisibility();chooseGroup($('equipment').value)};
$('home').onclick=home;
$('brandHome').onclick=e=>{e.preventDefault();if(loaded)home()};
$('robot').onclick=()=>{guided=false;$('guide').classList.remove('active');restoreVisibility();chooseGroup('tp80_he');};
$('outfeed').onclick=()=>{guided=false;$('guide').classList.remove('active');restoreVisibility();chooseGroup('outfeed',false);focusItems([...(groups.get('inspection')||[]).filter(o=>new T.Box3().setFromObject(o).getCenter(new T.Vector3()).x>0),...(groups.get('outfeed')||[])])};
$('top').onclick=()=>{guided=false;$('guide').classList.remove('active');restoreVisibility();focusItems(production(),new T.Vector3(.001,1,.001))};
$('shell').classList.toggle('active',shell);
$('shell').onclick=()=>{shell=!shell;facilities.forEach(o=>o.visible=(o.userData.Floor_Always_Visible||shell)&&!o.userData.Shell_Default_Hidden);$('shell').classList.toggle('active',shell);applyHallVisibility()};
$('wire').onclick=()=>{wire=!wire;meshes.forEach(o=>(Array.isArray(o.material)?o.material:[o.material]).forEach(m=>m.wireframe=wire));$('wire').classList.toggle('active',wire)};
$('focus').onclick=()=>focusItems(selectedPart?[selectedPart]:groups.get(selectedKey)||production());
$('isolate').onclick=()=>{if(selectedKey==='all'&&!selectedPart)return;pause();const keep=new Set();(selectedPart?[selectedPart]:groups.get(selectedKey)||[]).forEach(o=>o.traverse(m=>keep.add(m)));meshes.forEach(o=>o.visible=keep.has(o));isolated=true;applyHallVisibility();focusItems(selectedPart?[selectedPart]:groups.get(selectedKey)||[])};
$('restore').onclick=()=>{resetExplode();restoreVisibility();home()};
$('explode').onclick=()=>{if(exploded){resetExplode();return}pause();setTime(0);const items=selectedPart?[selectedPart]:groups.get(selectedKey)||production();const c=bounds(items).getCenter(new T.Vector3());for(const o of items){const w=o.getWorldPosition(new T.Vector3()),delta=w.clone().sub(c);if(delta.lengthSq()<1e-8)delta.set(0,1,0);o.position.copy(o.parent.worldToLocal(w.add(delta.normalize().multiplyScalar(.08))))}exploded=true;$('explode').textContent='收拢零件';model.updateMatrixWorld(true)};
$('togglePanel').onclick=()=>{$('inspector').classList.toggle('collapsed');$('togglePanel').textContent=$('inspector').classList.contains('collapsed')?'+':'−'};
const ray=new T.Raycaster(),pointer=new T.Vector2();let down;
renderer.domElement.onpointerdown=e=>down=[e.clientX,e.clientY];
function choose(e){pointer.set(e.clientX/innerWidth*2-1,1-e.clientY/innerHeight*2);ray.setFromCamera(pointer,camera);const hits=ray.intersectObjects(meshes.filter(o=>{if(!o.visible||o.name.startsWith('Flow_'))return false;let p=o.parent;while(p){if(!p.visible)return false;p=p.parent}return true}),false);if(!hits.length)return;let p=hits[0].object;while(p.parent&&!p.userData.CAD_Name&&!p.userData.Equipment_ID)p=p.parent;if(p.userData.Equipment_ID&&labels[p.userData.Equipment_ID])chooseGroup(p.userData.Equipment_ID,false);selectedPart=p;$('partName').textContent=p.userData.CAD_Label||p.userData.CAD_Name||p.name;$('origin').textContent=p.userData.Source_CAD_Part?'复用CAD '+p.userData.Source_CAD_Part:p.userData.CAD_Source_ID||p.userData.CAD_Name?'源 STEP CAD':'项目补建';selection.box.setFromObject(p);selection.visible=true}
renderer.domElement.onpointerup=e=>{if(down&&Math.hypot(e.clientX-down[0],e.clientY-down[1])<5)choose(e)};renderer.domElement.ondblclick=e=>{choose(e);if(selectedPart)focusItems([selectedPart])};
let guided=false,lastShot='',guideMode='main';
function pumpPhase(t){return t<8?'接收座待命':t<11?'吊具提升':t<16?'沿梁转运':t<20?'工件落位':t<22?'快接对接':t<30?'循环建压测试':t<32?'泄压断开':t<35?'吊具提升':t<40?'沿梁回送':t<44?'落回接收座':'完成 / 待命'}
function deviceStatus(k){const pt=Math.max(0,time-216);if(k==='_4164923'||k==='pump_test'||k.startsWith('schmalz'))return pumpPhase(pt);if(k==='_4109891')return pt>5&&pt<20?'循环测试中':'待机';if(k==='_4142626'||k==='_2532586'||k==='utilities')return '循环运行';if(k==='_4164922')return pt>22&&pt<30?'增压运行':'旁路循环';if(k==='bli100_c40_100____'||k==='box030_63_b5')return pt>3&&pt<9?'夹持检验':'松开待命';return ''}
function updateEquipmentTelemetry(){const pt=Math.max(0,time-216);
 const branch=['_4164922','_4142626','_2532586','_4109891','_4164923','pump_test','utilities','bli100_c40_100____','box030_63_b5'].includes(selectedKey)||selectedKey.startsWith('schmalz');
 const label=(names)=>names.forEach((v,i)=>$('metricLabel'+i).textContent=v);
 if(!branch){label(['载具','真空末端','检测夹爪','终检测头']);if(guided&&guideMode==='pump')$('phaseLabel').textContent=pumpPhase(pt);return}
 const smooth=v=>{v=Math.max(0,Math.min(1,v));return v*v*(3-2*v)},ramp=(a,b)=>smooth((pt-a)/(b-a));
 const travel=ramp(11,16)*(1-ramp(35,40)),lift=.10*ramp(8,11)-.22*ramp(16,20)+.22*ramp(32,35)-.10*ramp(40,44),dock=ramp(20,22)*(1-ramp(30,32));
 const fields=['palletState','vacuum','clampState','probeState'];
 let names=['循环水','测试接头','隔离阀','测试支路'],values=['循环中',dock>.999?'已对接':dock>.001?'移动中':'已断开',dock>.999?'开启':dock>.001?'切换中':'关闭',$('pressureValue').textContent];
 if(selectedKey==='_4109891'){names=['循环水','卧式泵','供回水','数据来源'];values=['循环中',pt>5&&pt<20?'测试中':'待机',pt>5&&pt<20?'测试循环':'待机','本地仿真']}
 if(selectedKey==='bli100_c40_100____'||selectedKey==='box030_63_b5'){const stroke=.012*ramp(3,4)*(1-ramp(8,9));names=['夹持行程','定位状态','试件','数据来源'];values=[(stroke*1000).toFixed(1)+' mm',pt>=4&&pt<8?'已夹紧':pt>=3&&pt<9?'动作中':'已松开','法兰试件','本地仿真'];$('axisValues').textContent='定位夹持 · '+(stroke*1000).toFixed(1)+' mm';}
 else $('axisValues').innerHTML=['_4164923','pump_test'].includes(selectedKey)||selectedKey.startsWith('schmalz')?`吊具相对初始位置<br>沿梁位移 ${(Math.sqrt(2)*.48*travel*1000).toFixed(0)} mm<br>工件升降 ${(lift*1000).toFixed(0)} mm`:'供水 → 测试支路 → 回液<br>阀位、仪表与流向同步演示';
 label(names);values.forEach((v,i)=>$(fields[i]).textContent=v);
 $('phaseLabel').textContent=deviceStatus(selectedKey)||pumpPhase(pt);
}
function updateBranches(){const pt=Math.max(0,time-216),test=pt>22&&pt<30,h=pt>5&&pt<20;const r=v=>Math.max(0,Math.min(1,v));const p=test?(.36+.01*Math.sin(pt*4))*r(pt-22)*r(30-pt):0;$('pumpPhase').textContent=pumpPhase(Math.max(0,time-216));$('waterState').textContent=running?'循环中':'暂停';$('horizontalState').textContent=h?'测试中':'待机';$('pressureValue').textContent=p.toFixed(2)+' MPa';$('verticalState').textContent=test?'测试中':'待机';document.querySelectorAll('[data-branch-at]').forEach(o=>o.classList.toggle('active',time>=Number(o.dataset.branchAt)&&time<Number(o.dataset.branchEnd)));}
$('pumps').onclick=()=>{guided=false;$('guide').classList.remove('active');restoreVisibility();chooseGroup('pump_test',false);focusItems([...(groups.get('pump_test')||[]),...(groups.get('_4164923')||[]),...(groups.get('schmalz_14_05_01_00361_b95elr09jfij2v89i0ccmte0b')||[])],new T.Vector3(.7,.65,1))};
$('water').onclick=()=>{guided=false;$('guide').classList.remove('active');restoreVisibility();chooseGroup('utilities',false);focusItems([...(groups.get('_4142626')||[]),...(groups.get('_4109891')||[])],new T.Vector3(.4,.7,1))};
$('guideMode').onchange=()=>{guideMode=$('guideMode').value;lastShot='';if(guided)guide()};
$('flowToggle').onclick=()=>{const show=$('flowToggle').getAttribute('aria-pressed')!=='true';$('flowToggle').setAttribute('aria-pressed',String(show));$('flowToggle').classList.toggle('active',show);meshes.filter(o=>o.name.startsWith('Flow_')).forEach(o=>o.visible=show)};

function guide(){if(guideMode!=='all'&&processUI){processUI.follow(time);return}if(guideMode==='all'){runDeviceTour();return}if(guideMode==='pump'){const key=time<8?'water':time<20?'lift':time<32?'wet':'returnPump';if(key===lastShot)return;lastShot=key;focusItems(key==='water'?[...(groups.get('_4142626')||[]),...(groups.get('_4109891')||[])]:[...(groups.get('pump_test')||[]),...(groups.get('_4164923')||[]),...(groups.get('schmalz_14_05_01_00361_b95elr09jfij2v89i0ccmte0b')||[])],new T.Vector3(.65,.65,1));return}const key=time<10?'feed':time<29?'robot':time<44?'inspection':'out';if(key===lastShot)return;lastShot=key;const pickItems=key==='feed'?(groups.get('conveyor')||[]):key==='robot'?[...(groups.get('tp80_he')||[]),...(groups.get('inspection')||[]).filter(o=>o.getWorldPosition(new T.Vector3()).x<0)]:key==='inspection'?(groups.get('inspection')||[]).filter(o=>new T.Box3().setFromObject(o).getCenter(new T.Vector3()).x>0):[...(groups.get('outfeed')||[]),...parts.filter(o=>o.name==='Carrier_Cycle'||o.name==='Motor_Cycle')];focusItems(pickItems,new T.Vector3(.35,.7,1));}
$('guide').onclick=()=>{guided=!guided;lastShot='';$('guide').classList.toggle('active',guided);if(guided){restoreVisibility();guide()}};
let last=performance.now(),ticks=0,elapsed=0,uiTimer=0,stopped=false;
function frame(now){if(stopped)return;requestAnimationFrame(frame);if(document.hidden){last=now;return;}const dt=Math.min((now-last)/1000,.1);last=now;if(running&&mixer){const next=time+dt*speed;total+=dt*speed;if(next>=duration){completed++;pause();setTime(duration-.001);$('systemState').textContent='工单完成 · 套件已入库';$('play').innerHTML='<span>✓</span> 工单完成';}else{time=next;mixer.setTime(time+1/24);extraMixers.forEach(m=>m.setTime((extraAssets.get('hall')?.mix===m?time%48:time)+1/24));model.updateMatrixWorld(true)}uiTimer+=dt;if(uiTimer>.12){updateUI();uiTimer=0}}processUI?.animate(time);if(guided&&loaded){if(guideMode==='all'&&running)tourClock+=dt;guide()}controls.update();renderer.render(scene,camera);ticks++;elapsed+=dt;if(elapsed>2){$('fps').textContent=`${Math.round(ticks/elapsed)} fps`;ticks=0;elapsed=0}}requestAnimationFrame(frame);
function disposeViewer(){
 if(stopped)return;stopped=true;running=false;controls.dispose();
 const geometries=new Set(),materials=new Set(),textures=new Set();
 scene.traverse(o=>{if(!o.isMesh)return;if(o.geometry)geometries.add(o.geometry);const list=Array.isArray(o.material)?o.material:[o.material];for(const mat of list){if(!mat)continue;materials.add(mat);for(const value of Object.values(mat))if(value?.isTexture)textures.add(value)}});
 geometries.forEach(g=>g.dispose());materials.forEach(m=>m.dispose());textures.forEach(t=>t.dispose());
 renderer.dispose();
}
addEventListener('pagehide',disposeViewer,{once:true});

addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight)});

const extraMixers=[],extraAssets=new Map(),preciseAssets=new Set(),detailLoading=new Set();let cutaway=true,showRoof=false,hideCovers=false;
const placements={silo:[-8.6,0,2.3],assembly:[-8.5,0,-1.8],accessories:[7,.93,2.45],belt:[8,0,-2.2]};
const sourceCounts={silo:1353,assembly:1219,accessories:244,belt:158};
function applyHallVisibility(){for(const m of meshes){if(m.userData.Hall_Layer){const bb=m.userData.Hall_Beam_Overhead;m.visible=shell&&(m.userData.Hall_Layer==='roof'?showRoof:(!cutaway||!m.userData.Hide_In_Cutaway)&&(!cutaway||!bb))||m.userData.Hall_Layer==='ground';if(isolated&&selectedKey!==m.userData.Equipment_ID)m.visible=false;}if(m.userData.Inspection_Cover)m.visible=!hideCovers&&(!isolated||selectedKey===m.userData.Equipment_ID);} }
function registerExtra(key,g,detailed=false){
 const sceneRoot=g.scene;sceneRoot.name='Extra_'+key;model.add(sceneRoot);if(placements[key])sceneRoot.position.set(...placements[key]);
 // Apply the compact building layout before selection and camera bounds are registered.
 if(key==='hall'){
  fitProductionHall(T,sceneRoot);
  g.animations=g.animations.map(source=>{
   const clip=source.clone();
   clip.tracks=clip.tracks.filter(track=>T.PropertyBinding.findNode(sceneRoot,T.PropertyBinding.parseTrackName(track.name).nodeName));
   return clip;
  }).filter(clip=>clip.tracks.length);
 }
 const entries=[];sceneRoot.updateMatrixWorld(true);sceneRoot.traverse(o=>{if(o.isMesh){if(o.userData.Hall_Layer==='structure'&&new T.Box3().setFromObject(o).min.y>4.9)o.userData.Hall_Beam_Overhead=true;o.userData.Equipment_ID=o.userData.Equipment_ID||'cad_'+key;entries.push(o);meshes.push(o);parts.push(o);saved.set(o,o.position.clone());const id=o.userData.Equipment_ID;if(!groups.has(id))groups.set(id,[]);groups.get(id).push(o);}});
 let mix=null;if(g.animations.length){mix=new T.AnimationMixer(sceneRoot);g.animations.forEach(c=>mix.clipAction(c).play());mix.setTime((key==='hall'?time%48:time)+1/24);extraMixers.push(mix);}
 extraAssets.set(key,{root:sceneRoot,entries,mix});if(detailed)preciseAssets.add(key);
 for(const id of new Set(entries.map(o=>o.userData.Equipment_ID))){if(![...$('equipment').options].some(o=>o.value===id)){const opt=document.createElement('option');opt.value=id;opt.textContent=labels[id]||id;$('equipment').append(opt);}}
 applyHallVisibility();model.updateMatrixWorld(true);syncDetailButton();if(selectedKey==='cad_'+key)chooseGroup(selectedKey,false);
}
function removeExtra(key){const asset=extraAssets.get(key);if(!asset)return;if(asset.mix){asset.mix.stopAllAction();asset.mix.uncacheRoot(asset.root);const i=extraMixers.indexOf(asset.mix);if(i>=0)extraMixers.splice(i,1);}const old=new Set(asset.entries);parts=parts.filter(o=>!old.has(o));meshes=meshes.filter(o=>!old.has(o));for(const [id,items]of groups)groups.set(id,items.filter(o=>!old.has(o)));asset.root.removeFromParent();asset.root.traverse(o=>{if(o.isMesh)o.geometry.dispose()});extraAssets.delete(key);}
async function loadFactoryAssets(){
 const loader=new GLTFLoader();try{
 const hall=await loader.loadAsync('./factory-hall-active.glb');registerExtra('hall',hall);$('assetLoad').textContent='完整厂房已载入 · 加载补充CAD…';
 for(const key of ['silo','assembly','accessories','belt']){const g=await loader.loadAsync('./assets-overview/'+key+'-active-flow.glb');registerExtra(key,g);$('assetLoad').textContent='已载入 '+(extraAssets.size-1)+'/4 套补充 CAD';}
 const transfer=await loader.loadAsync('./continuous-transfer.glb');registerExtra('transfer',transfer);
 processUI=await createProcessUI({T,model,scene,groups,chooseGroup,focusItems,controls,camera,prepareTourView});duration=264;loaded=true;
 for(const id of ['play','step','reset','timeline'])$(id).disabled=false;
 $('assetLoad').textContent='连续工单已就绪 · 23 道工序 · 同一物料逐站流转';$('systemState').textContent='连续工艺就绪';setTime(0);

 }catch(e){$('assetLoad').textContent='补充资产载入失败，可刷新重试';console.error(e)}
}
function syncDetailButton(){const key=selectedKey.replace('cad_',''),valid=key in placements;$('cadQuick').disabled=!valid||preciseAssets.has(key)||detailLoading.has(key);$('cadQuick').textContent=preciseAssets.has(key)?'精细 CAD ✓':'精细 CAD';$('coversQuick').disabled=!['silo','assembly'].includes(key);$('coversQuick').classList.toggle('active',hideCovers);$('cadDetail').disabled=!valid||preciseAssets.has(key)||detailLoading.has(key);$('cadDetail').textContent=detailLoading.has(key)?'载入精细CAD…':preciseAssets.has(key)?'已载入 0.10 mm CAD':'加载精细 CAD';$('covers').disabled=!['silo','assembly'].includes(key);}
$('cadDetail').onclick=async()=>{const key=selectedKey.replace('cad_','');if(!(key in placements)||detailLoading.has(key))return;detailLoading.add(key);syncDetailButton();$('assetLoad').textContent='载入 '+sourceCounts[key]+' 个精细CAD零件…';try{const g=await new GLTFLoader().loadAsync('./assets/'+key+'-active-flow.glb');removeExtra(key);registerExtra(key,g,true);$('assetLoad').textContent=labels['cad_'+key]+' · 0.10 mm曲面细分 / 无减面';}catch(e){$('assetLoad').textContent='精细CAD加载失败，请重试';console.error(e)}finally{detailLoading.delete(key);syncDetailButton();}};
$('covers').onclick=()=>{hideCovers=!hideCovers;$('covers').classList.toggle('active',hideCovers);$('coversQuick').classList.toggle('active',hideCovers);applyHallVisibility()};
$('cutaway').onclick=()=>{cutaway=!cutaway;if(!cutaway)showRoof=true;$('cutaway').classList.toggle('active',cutaway);$('roof').classList.toggle('active',showRoof);applyHallVisibility()};
$('roof').onclick=()=>{showRoof=!showRoof;$('roof').classList.toggle('active',showRoof);applyHallVisibility()};
$('hallView').onclick=()=>{guided=false;$('guide').classList.remove('active');restoreVisibility();chooseGroup('hall_structure',false);focusItems(parts.filter(o=>o.userData.Hall_Layer),new T.Vector3(.65,.85,1))};
$('newAssets').onclick=()=>{guided=false;$('guide').classList.remove('active');restoreVisibility();chooseGroup('cad_silo',false);focusItems([...(groups.get('cad_silo')||[]),...(groups.get('cad_assembly')||[])],new T.Vector3(.65,.8,1))};
function updateFacilityTelemetry(){
 const key=selectedKey.replace('cad_','');['资产类型','模型精度','当前用途','数据来源'].forEach((v,i)=>$('metricLabel'+i).textContent=v);
 const iscad=key in placements;let vals=iscad?['源 STEP',preciseAssets.has(key)?'0.10 mm':'总览 / 可加载精细版',key==='silo'?'16 工位缓存':key==='accessories'?'气动定位检验':key==='belt'?'三段输送分流':'多工位机构循环','用户本地资料']:['厂房与配套','按 CAD 尺寸建模','项目布局适配','R388 / 项目补建'];
 if(key==='accessories'){const stroke=25*devicePulse(time,12);$('metricLabel2').textContent='活塞杆行程';vals[2]=stroke.toFixed(1)+' mm';}
 if(key==='silo'){const smooth=v=>{v=Math.max(0,Math.min(1,v));return v*v*(3-2*v)},stroke=254*smooth((time-2)/5)*(1-smooth((time-43)/5));$('metricLabel2').textContent='工位分度';vals[2]=stroke.toFixed(0)+' / 254 mm';}
 if(key==='assembly'){$('metricLabel2').textContent='机构循环';vals[2]=assemblyPhase(time);}
 if(key==='belt'){$('metricLabel2').textContent='输送状态';vals[2]=beltPhase(time);}
 ['palletState','vacuum','clampState','probeState'].forEach((id,i)=>$(id).textContent=vals[i]);$('axisValues').innerHTML=iscad?`源CAD零件 ${sourceCounts[key]} 个<br>原比例 1:1 · ${preciseAssets.has(key)?'精细版已加载':'总览动画已启用 / 可升级精细版'}`:'生产车间 24 × 12 m<br>主要开间 6 m · 厂房边界贴合产线';$('origin').textContent=iscad?'本地 STEP / 多源 CAD':'DWG 尺寸依据 + 项目补建';$('deviceState').textContent=iscad?((running?'运行 / ':'暂停 / ')+(key==='assembly'?assemblyPhase(time):key==='belt'?beltPhase(time):key==='accessories'?'双缸定位循环':'料仓分度循环')):selectedKey==='hall_services'?'风机运行 / 公用工程':'固定设施 / 生产支撑';
}

$('cadQuick').onclick=()=>$('cadDetail').click();$('coversQuick').onclick=()=>$('covers').click();

// A complete equipment route covers every selectable device and workshop support system.
let tourClock=0,tourIndex=-1;
function devicePulse(t,period=8){const q=t%period,sm=v=>{v=Math.max(0,Math.min(1,v));return v*v*(3-2*v)};return sm(q-1)*(1-sm((q-3)/2))}
function assemblyPhase(t){const q=t%8;return q<1?'进料定位':q<3?'夹紧 / 工具进给':q<5?'检验 / 机构回程':'松开 / 待下一件'}
function beltPhase(t){const q=t%12;return q<2?'主带送料':q<5?'双杆推料分流':q<8?'支带输送 / 转向':'周转箱收料 / 复位'}
function tourKeys(){return [...$('equipment').options].map(o=>o.value).filter(k=>k!=='all'&&(groups.get(k)||[]).length).sort((a,b)=>(labels[a]||a).localeCompare(labels[b]||b))}
function runDeviceTour(force=false){const keys=tourKeys();if(!keys.length)return;const idx=Math.floor(tourClock/5)%keys.length;if(force||idx!==tourIndex){tourIndex=idx;resetExplode();prepareTourView(keys[idx]);chooseGroup(keys[idx]);$('tourProgress').textContent=`${idx+1} / ${keys.length} · ${labels[keys[idx]]||keys[idx]}`;} $('tour').classList.add('active');}
function startTour(){tourClock=0;tourIndex=-1;guideMode='all';$('guideMode').value='all';guided=true;$('guide').classList.add('active');runDeviceTour(true);if(!running)$('play').click();}
$('tour').onclick=()=>{if(guided&&guideMode==='all'){guided=false;$('guide').classList.remove('active');$('tour').classList.remove('active');$('tourProgress').textContent='全设备巡览已停止';}else startTour()};
function tourStep(delta){const keys=tourKeys();if(!keys.length)return;const idx=(keys.indexOf(selectedKey)+delta+keys.length)%keys.length;guided=false;$('guide').classList.remove('active');$('tour').classList.remove('active');resetExplode();prepareTourView(keys[idx]);chooseGroup(keys[idx]);$('tourProgress').textContent=`${idx+1} / ${keys.length} · ${labels[keys[idx]]||keys[idx]}`;}
$('prevDevice').onclick=()=>tourStep(-1);$('nextDevice').onclick=()=>tourStep(1);
function prepareTourView(key){shell=true;showRoof=key==='hall_roof';cutaway=key!=='hall_roof'&&key!=='hall_envelope';hideCovers=['cad_silo','cad_assembly'].includes(key);$('shell').classList.add('active');$('roof').classList.toggle('active',showRoof);$('cutaway').classList.toggle('active',cutaway);$('coversQuick').classList.toggle('active',hideCovers);restoreVisibility();}
