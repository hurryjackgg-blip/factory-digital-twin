import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { prepareExhaustFans, prepareSchemeBHall } from './hall-layout.js';
import { fitReviewedProductionHall } from './hall-production-fit.js';
import { prepareHallVisibility, updateHallVisibility } from './hall-visibility.js';
import { fitInspectionStation } from './v43-inspection.js';
import { createVisionScan } from './v43-vision-scan.js';
import { TELEMETRY_GROUPS, groupStates, deviceStates, resolveTwinMode, isLineRunning, animationSpeedFactor, isSnapshotStale, hudRows } from './twin-state.mjs';

const FIRST_FRAME = 1 / 24;
const WORKPIECE_CLIP = 'PART_009-R10C05_全流程';
const WORKPIECE_OBJECT = 'Workpiece_·_料盘件_009-R10C05';
const MODEL_RELEASE = './releases/v43/';
const HALL_MODEL = './factory-hall-active.glb?v=5d58f61c';
const REAR_WALL_MODEL = './hall-back-fan-opening.glb';
const FAN_FRAME_INTERVAL_MS = 1000 / 24;
const FAN_TURN_MS = 1000;

const stations = {
  feeder: { label: '机械臂上料', match: /^(?:六轴机械手装配体$|TRAY_|GG-ASM_AF0_ASM)/ },
  conveyor: { label: '主线输送', match: /^滚筒输送线_16段/ },
  machining: { label: '夹持与机床加工', match: /^(?:六轴机械手装配体003|GS-260MS_|FIX_|DOOR_Pivot|21-)/ },
  inspection: { label: '视觉检测与出料', match: /^(?:六轴机械手装配体001|AQA-021|GATE_STOPPER_VIS|VIS_SCAN_LINE)/ },
  air: { label: '气源与阀组', match: /^(?:AIR_STATION_|Valve_4|Service_Piston_)/ },
  fire: { label: '消防设施', match: /^(?:6-4消火栓|FIRE_EXTINGUISHER_|FIRE_HYDRANT_)/ },
};
const DEVICE_OPTION_NAMES = {
  feeder: '托盘阵列上料机',
  conveyor: '滚筒输送线（16 段）',
  machining: '立式铣削中心',
  inspection: '在线视觉复核单元',
  air: '气源与阀组',
  fire: '消防设施',
};
const modelDevices = {
  FEEDER_001: { telemetry: 'FEEDER_001', label: '托盘阵列上料机', match: /^GG-ASM_AF0_ASM$/ },
  CONVEYOR_001: { telemetry: 'CONVEYOR_001', label: '滚筒输送线（16 段）', match: /^滚筒输送线_16段$/ },
  CNC_001: { telemetry: 'MOTOR_001', label: '立式铣削中心', match: /^21-000 General Assembly$/ },
  ROBOT_001: { telemetry: 'ROBOT_001', label: '六轴机械臂 · 上料取件（A 机）', match: /^六轴机械手装配体$/ },
  ROBOT_002: { telemetry: 'ROBOT_001', label: '六轴机械臂 · 加工上下料（C 机）', match: /^六轴机械手装配体\.003$/ },
  ROBOT_003: { telemetry: 'ROBOT_001', label: '六轴机械臂 · 检测下线（B 机）', match: /^六轴机械手装配体\.001$/ },
  VISION_001: { telemetry: 'VISION_001', label: '在线视觉复核单元', match: /^AQA-021-A01-$/ },
  STOPPER_001: { label: '气动拦截挡停（近端）', match: /^GATE_STOPPER$/ },
  STOPPER_002: { label: '气动拦截挡停（视觉工位）', match: /^GATE_STOPPER_VIS$/ },
  SAFETY_001: { label: '急停柱、隔离围栏与防撞柱', match: /^(?:ESTOP_POST_00[12]$|安全 · 急停隔离围栏$|安全 · 防撞柱螺栓(?:\.\d{3})?$)/ },
};
const workpieceStages = [
  { start: 0, label: '机械臂上料', station: 'feeder' },
  { start: 6, label: '滚筒输送', station: 'conveyor' },
  { start: 13.75, label: '取件与加工', station: 'machining' },
  { start: 55.6, label: '回送输送', station: 'conveyor' },
  { start: 62.2, label: '检测与出料', station: 'inspection' },
];

const auxiliaryStages = [{ start: 0, label: '气源与辅助设备', station: 'air' }];
let stages = workpieceStages;

const $ = id => document.getElementById(id);
const scene = new T.Scene();
scene.background = new T.Color('#182a34');
scene.fog = new T.Fog('#182a34', 100, 230);
const initialTheme = new URLSearchParams(location.search).get('theme') === 'light' ? 'light' : 'dark';
let currentTheme = initialTheme;
let hemisphereLight;
let keyLight;

// 白天 / 夜晚：三维场景背景、雾和灯光随主题切换；父页面通过 postMessage 同步。
function applyTheme(name) {
  const light = name === 'light';
  currentTheme = light ? 'light' : 'dark';
  document.documentElement.dataset.theme = currentTheme;
  scene.background.set(light ? '#dfe8f0' : '#182a34');
  scene.fog.color.set(light ? '#dfe8f0' : '#182a34');
  if (hemisphereLight) hemisphereLight.intensity = light ? 2.4 : 1.25;
  if (keyLight) keyLight.intensity = light ? 2.5 : 1.8;
  if (renderer) renderer.toneMappingExposure = light ? 1.05 : 1;
  dirty = true;
}
addEventListener('message', event => {
  if (event.origin !== location.origin) return;
  if (event.data?.type === 'twin-theme') applyTheme(event.data.theme === 'light' ? 'light' : 'dark');
});
const camera = new T.PerspectiveCamera(42, innerWidth / innerHeight, 0.025, 260);
camera.position.set(20, 16, 23);
let renderer;
let controls;
let production;
let hall;
let running = false;
let speed = 1;
let time = 0;
let processDuration = 0;
let auxiliaryDuration = 0;
let duration = 0;
let lastFrame;
let frameId;
let dirty = true;
let selection;
let selectedStation = 'all';
let stageIndex = -1;
let stageButtons = [];
let following = false;
let flight;
let vision;
let mainClock;
let auxiliaryClock;
let exhaustFans = [];
let lastFanFrame = -Infinity;
const fanFrustum = new T.Frustum();
const viewProjection = new T.Matrix4();
const renderables = [];
const pickable = [];
const selectable = new Map();
const deviceMeshes = new Map();
const modelByMesh = new Map();
const stationMeshes = new Map();
const visibility = { shell: true, cutaway: true, showRoof: false, isolated: false, selectedKey: 'all' };

function showError(error) {
  console.error('v43 模型加载失败', error);
  $('loading').querySelector('h2').textContent = '三维车间加载失败';
  $('loadText').textContent = '首次启动请在 apps/web 执行 npm run models:prepare，生成模型后重新加载。';
  $('retryModel').hidden = false;
  parent.postMessage({ type: 'continuous-twin-error', message: 'v43 模型加载失败' }, location.origin);
}

function rawName(gltf, object) {
  const nodeIndex = gltf.parser.associations.get(object)?.nodes;
  return gltf.parser.json.nodes[nodeIndex]?.name || object.name;
}

function prepareProduction(asset, hallAsset) {
  // Matched architectural objects use the current hall's repaired geometry.
  // The imported plant keeps its original metre coordinates and animation targets.
  const stem = name => name.replace(/\.\d{3}$/, '');
  const hallNames = new Set();
  hallAsset.scene.traverse(object => hallNames.add(stem(rawName(hallAsset, object))));
  const hasOfficeSign = hallAsset.scene.getObjectByName('Office_sign_lettering')?.userData.Label === '恒智智造工厂';
  for (const root of [...asset.scene.children]) {
    const name = rawName(asset, root);
    // v43 exports the old lettering as a separate mesh named Text.
    if ((hasOfficeSign && name === 'Text') || hallNames.has(stem(name)) ||
      /^(?:6-4消火栓|FIRE_HYDRANT|FIRE_EXTINGUISHER|Hall_Fan_|RF3_|SB_|EM5_|完整环氧地坪|厂房基础地坪|roof_seam|office_(?:frame|mullion|window))/.test(name)) {
      root.removeFromParent();
    }
  }
  // The current hall carries the reviewed symmetric fire fixtures. Legacy
  // hydrants and extinguishers are excluded above to avoid duplicate equipment.
}

function createClock(root, clips) {
  const mixer = new T.AnimationMixer(root);
  const actions = clips.map(clip => {
    const action = mixer.clipAction(clip).play();
    action.paused = true;
    return action;
  });
  let previousTime;
  return {
    seek(seconds) {
      if (seconds === previousTime) return;
      previousTime = seconds;
      for (const action of actions) {
        action.time = Math.min(seconds + FIRST_FRAME, action.getClip().duration);
      }
      mixer.update(0);
    },
    dispose() {
      mixer.stopAllAction();
      mixer.uncacheRoot(root);
    },
  };
}

function registerMeshes(asset) {
  const deviceRoots = new Map();
  for (const root of production.children) {
    const name = rawName(asset, root);
    const device = Object.entries(modelDevices).find(([, entry]) => entry.match.test(name))?.[0];
    if (device) deviceRoots.set(root, device);
  }
  production.traverse(mesh => {
    if (!mesh.isMesh) return;
    renderables.push(mesh);
    pickable.push(mesh);
    let parent = mesh;
    while (parent.parent !== production) parent = parent.parent;
    const device = deviceRoots.get(parent);
    if (device) {
      if (!deviceMeshes.has(device)) deviceMeshes.set(device, []);
      deviceMeshes.get(device).push(mesh);
      modelByMesh.set(mesh, device);
    }
    const station = Object.entries(stations).find(([, entry]) => entry.match.test(parent.name))?.[0];
    if (!station) return;
    const objects = stationMeshes.get(station) || [];
    objects.push(mesh);
    stationMeshes.set(station, objects);
    selectable.set(mesh, station);
  });
  hall.traverse(mesh => {
    if (mesh.isMesh) renderables.push(mesh);
  });
  for (const [key, station] of Object.entries(stations)) {
    if (stationMeshes.has(key)) $('equipment').add(new Option(DEVICE_OPTION_NAMES[key] || station.label, key));
  }
  const group = document.createElement('optgroup');
  group.label = '三维设备';
  for (const [code, device] of Object.entries(modelDevices)) {
    if (deviceMeshes.has(code)) group.append(new Option(device.label, code));
  }
  $('equipment').append(group);
}

function frameOfBox(box, direction = new T.Vector3(.38, .8, 1), padding = 1.06) {
  if (box.isEmpty()) return null;
  const center = box.getCenter(new T.Vector3());
  const forward = direction.clone().normalize();
  const right = new T.Vector3().crossVectors(camera.up, forward).normalize();
  const up = new T.Vector3().crossVectors(forward, right);
  const tangent = Math.tan(T.MathUtils.degToRad(camera.fov / 2));
  let distance = 0.8;
  for (const x of [box.min.x, box.max.x]) {
    for (const y of [box.min.y, box.max.y]) {
      for (const z of [box.min.z, box.max.z]) {
        const vertex = new T.Vector3(x, y, z).sub(center);
        distance = Math.max(distance, vertex.dot(forward) + Math.max(
          Math.abs(vertex.dot(right)) / (tangent * camera.aspect * .84),
          Math.abs(vertex.dot(up)) / (tangent * .72),
        ));
      }
    }
  }
  return { target: center, position: center.clone().addScaledVector(forward, distance * padding) };
}

function frameOf(objects, direction, padding) {
  const box = new T.Box3();
  for (const object of objects) box.expandByObject(object);
  if (box.isEmpty()) return null;
  return frameOfBox(box, direction, padding);
}

function fit(objects, direction, padding) {
  const frame = frameOf(objects, direction, padding);
  if (!frame) return;
  flight = undefined;
  controls.target.copy(frame.target);
  camera.position.copy(frame.position);
  controls.update();
  dirty = true;
}

// 工序跟随：播放到某个工序时，相机平滑落到该工位的取景框。
// view 为该工位的观察方向；keep 用于剔除同工位里被拉得很远的零件（例如沿线的料盘）。
const STATION_FOLLOW = {
  feeder: { view: new T.Vector3(.52, .6, 1), keep: /^GG-ASM_AF0_ASM$/ },
  conveyor: { view: new T.Vector3(.3, .8, 1) },
  machining: { view: new T.Vector3(.6, .56, .95) },
  inspection: { view: new T.Vector3(.12, .62, 1) },
  air: { view: new T.Vector3(.6, .7, 1) },
  fire: { view: new T.Vector3(.6, .7, 1) },
};
const FLIGHT_MILLISECONDS = 900;

function flyTo(frame) {
  if (!frame) return;
  flight = {
    fromPosition: camera.position.clone(),
    fromTarget: controls.target.clone(),
    toPosition: frame.position,
    toTarget: frame.target,
    startedAt: performance.now(),
  };
}

function updateFlight(now) {
  if (!flight) return;
  const progress = Math.min(1, (now - flight.startedAt) / FLIGHT_MILLISECONDS);
  const eased = progress < .5 ? 4 * progress ** 3 : 1 - (-2 * progress + 2) ** 3 / 2;
  camera.position.lerpVectors(flight.fromPosition, flight.toPosition, eased);
  controls.target.lerpVectors(flight.fromTarget, flight.toTarget, eased);
  dirty = true;
  if (progress >= 1) flight = undefined;
}

function stationRoot(mesh) {
  let parent = mesh;
  while (parent.parent && parent.parent !== production) parent = parent.parent;
  return parent.name;
}

function followStage(index) {
  const stage = stages[index];
  if (!stage) return;
  selectStation(stage.station);
  const follow = STATION_FOLLOW[stage.station] ?? {};
  let objects = (stationMeshes.get(stage.station) ?? []).filter(mesh => mesh.visible);
  if (follow.keep) objects = objects.filter(mesh => follow.keep.test(stationRoot(mesh)));
  flyTo(frameOf(objects.length ? objects : productionView(), follow.view, 1.16));
}

function setFollowing(value) {
  following = value;
  toggleState('follow', following);
  if (!following) {
    flight = undefined;
    return;
  }
  followStage(Math.max(stageIndex, 0));
}

function cancelFollowing() {
  if (following) setFollowing(false);
}

function productionView() {
  return ['feeder', 'conveyor', 'machining', 'inspection'].flatMap(key => stationMeshes.get(key) ?? []);
}

function toggleState(id, state) {
  $(id).classList.toggle('active', state);
  $(id).setAttribute('aria-pressed', String(state));
}

function applyVisibility() {
  for (const mesh of pickable) {
    mesh.visible = !visibility.isolated || selectable.get(mesh) === selectedStation
      || modelByMesh.get(mesh) === selectedStation || mesh === selection;
  }
  updateHallVisibility(renderables, visibility);
  toggleState('shell', visibility.shell);
  toggleState('roof', visibility.showRoof);
  toggleState('cutaway', visibility.cutaway);
  toggleState('isolate', visibility.isolated);
  dirty = true;
}

function selectStation(key) {
  selectedStation = key;
  $('equipment').value = key;
  $('partName').textContent = '未选择';
  selection = undefined;
  visibility.isolated = false;
  applyVisibility();
  updateDeviceLive();
}

/** 选中设备后，在面板里显示该设备的实时状态（全部来自后端快照）。 */
function updateDeviceLive() {
  const box = $('deviceLive');
  if (!box) return;
  if (selectedStation === 'all' || twinState.devices.size === 0) {
    box.hidden = true;
    return;
  }
  const model = modelDevices[selectedStation];
  const state = model
    ? deviceStates(twinState.snapshot)[model.telemetry]
    : groupStates(twinState.snapshot, TELEMETRY_GROUPS)[selectedStation];
  if (!state) {
    box.hidden = true;
    return;
  }
  box.hidden = false;
  box.textContent = '';
  const dot = document.createElement('i');
  dot.style.background = state.color;
  const text = document.createElement('span');
  text.textContent = `状态：${state.label}`;
  const time = document.createElement('small');
  time.textContent = twinState.snapshot?.ts
    ? '更新 ' + new Date(twinState.snapshot.ts).toLocaleTimeString('zh-CN', { hour12: false })
    : '--';
  box.append(dot, text, time);
}

function home() {
  Object.assign(visibility, { shell: true, cutaway: true, showRoof: false });
  selectStation('all');
  fit(productionView());
}

function currentObjects() {
  return selection ? [selection] : deviceMeshes.get(selectedStation) ?? stationMeshes.get(selectedStation) ?? productionView();
}

function applyCameraFrame(frame) {
  if (!frame) return;
  flight = undefined;
  controls.target.copy(frame.target);
  camera.position.copy(frame.position);
  controls.update();
  dirty = true;
}

const DEVICE_FOCUS_STYLE = {
  CONVEYOR_001: { segment: true },
  ROBOT_001: { padding: 0.55 },
  ROBOT_002: { padding: 0.55 },
  ROBOT_003: { padding: 0.55 },
};

/** 设备近景：输送线只取中间一段，机床取主体，机械臂贴近本体。 */
function deviceFocusFrame(code) {
  const meshes = deviceMeshes.get(code);
  if (!meshes || !meshes.length) return null;
  const style = DEVICE_FOCUS_STYLE[code] ?? {};
  if (style.segment) {
    const box = new T.Box3();
    for (const mesh of meshes) box.expandByObject(mesh);
    if (box.isEmpty()) return null;
    const size = box.getSize(new T.Vector3());
    const axis = size.x >= size.z ? 'x' : 'z';
    const center = box.getCenter(new T.Vector3());
    const half = Math.max(size[axis] / 16 / 2, 0.4);
    const slice = box.clone();
    slice.min[axis] = center[axis] - half;
    slice.max[axis] = center[axis] + half;
    return frameOfBox(slice, undefined, 0.75);
  }
  return frameOf(meshes, style.direction, style.padding ?? 0.65);
}

function focusSelection() {
  applyCameraFrame(deviceFocusFrame(selectedStation) ?? frameOf(currentObjects()));
}

function seek(seconds) {
  time = T.MathUtils.clamp(seconds, 0, duration);
  mainClock?.seek(stages === auxiliaryStages ? 0 : time);
  auxiliaryClock?.seek(time);
  vision?.update(time, stages !== auxiliaryStages);
  $('timeline').value = time;
  $('timelineTrack').style.setProperty('--progress', time / duration * 100 + '%');
  $('cycleTime').textContent = time.toFixed(1) + ' / ' + duration.toFixed(1) + ' s';
  const active = stages.findLastIndex(stage => stage.start <= time);
  if (stageIndex !== active) {
    stageIndex = active;
    $('phaseLabel').textContent = stages[active].label;
    stageButtons.forEach((button, index) => {
      button.setAttribute('aria-current', index === active ? 'step' : 'false');
      button.parentElement.classList.toggle('current', index === active);
      button.parentElement.classList.toggle('past', index < active);
    });
    if (following) followStage(active);
  }
  dirty = true;
}

function setRunning(value) {
  running = value;
  $('play').textContent = running ? '暂停动画' : time > 0 && time < duration ? '继续播放' : '播放动画';
  $('systemState').textContent = running ? '动画播放中' : time >= duration ? '演示完成' : '已暂停';
}

function jumpToStage(index) {
  const stage = stages[index];
  seek(stage.start);
  setRunning(false);
  selectStation(stage.station);
  if (following) followStage(index);
  else fit(currentObjects());
}

function useAnimationRange(auxiliary) {
  stages = auxiliary ? auxiliaryStages : workpieceStages;
  duration = auxiliary ? auxiliaryDuration : processDuration;
  $('timeline').max = duration;
  $('step').disabled = stages.length < 2;
  stageIndex = -1;
  stageButtons = stages.map((stage, index) => {
    const wrapper = document.createElement('div');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = stage.label;
    button.title = stage.start.toFixed(2) + ' s';
    button.onclick = () => jumpToStage(index);
    wrapper.append(button);
    return button;
  });
  $('processSteps').replaceChildren(...stageButtons.map(button => button.parentElement));
  const ticks = stages.slice(1).map(stage => {
    const tick = document.createElement('span');
    tick.style.left = stage.start / duration * 100 + '%';
    return tick;
  });
  $('timelineTicks').replaceChildren(...ticks);
  seek(0);
  setRunning(false);
  if (auxiliary) {
    selectStation('air');
    fit(currentObjects());
  } else {
    home();
  }
  if (following) followStage(0);
}

function bindControls() {
  $('home').onclick = () => { cancelFollowing(); home(); };
  $('brandHome').onclick = event => { event.preventDefault(); cancelFollowing(); home(); };
  $('top').onclick = () => { cancelFollowing(); fit(currentObjects(), new T.Vector3(0, 1, .001)); };
  $('follow').onclick = () => setFollowing(!following);
  // 视觉检测：跳到工件进入检测工位前，拉近取景并播放检测动画。
  $('vision').onclick = () => {
    cancelFollowing();
    const index = stages.findIndex(stage => stage.station === 'inspection');
    if (index < 0) return;
    const stage = stages[index];
    const range = vision?.findWindow(stage.start, Math.min(stage.start + 22, duration));
    const start = range ? Math.max(stage.start, range.start - .8) : stage.start;
    selectStation('inspection');
    seek(start);
    setRunning(true);
    const frame = vision ? vision.demoView() : null;
    if (frame) flyTo(frame);
    else fit(currentObjects());
  };
  $('hallView').onclick = () => {
    cancelFollowing();
    selectStation('all');
    Object.assign(visibility, { shell: true, cutaway: false, showRoof: true });
    applyVisibility();
    fit([hall], new T.Vector3(.68, .65, 1));
  };
  $('cutaway').onclick = () => {
    visibility.shell = true;
    visibility.cutaway = !visibility.cutaway;
    visibility.showRoof = !visibility.cutaway;
    applyVisibility();
  };
  $('roof').onclick = () => {
    visibility.shell = true;
    visibility.showRoof = !visibility.showRoof;
    applyVisibility();
  };
  $('shell').onclick = () => { visibility.shell = !visibility.shell; applyVisibility(); };
  $('wire').onclick = () => {
    const wireframe = $('wire').getAttribute('aria-pressed') === 'false';
    const materials = new Set(renderables.flatMap(mesh => Array.isArray(mesh.material) ? mesh.material : [mesh.material]));
    for (const material of materials) material.wireframe = wireframe;
    toggleState('wire', wireframe);
    dirty = true;
  };
  $('equipment').onchange = () => {
    cancelFollowing();
    selectStation($('equipment').value);
    focusSelection();
  };
  $('focus').onclick = () => { cancelFollowing(); focusSelection(); };
  $('isolate').onclick = () => {
    if (!selection && selectedStation === 'all') return;
    visibility.isolated = !visibility.isolated;
    applyVisibility();
  };
  $('togglePanel').onclick = () => {
    const collapsed = $('inspector').classList.toggle('collapsed');
    $('togglePanel').textContent = collapsed ? '+' : '−';
    $('togglePanel').setAttribute('aria-expanded', String(!collapsed));
    $('togglePanel').setAttribute('aria-label', collapsed ? '展开设备面板' : '收起设备面板');
  };
  $('animationRange').onchange = () => useAnimationRange($('animationRange').value === 'auxiliary');
  $('speed').onchange = () => { speed = Number($('speed').value); };
  $('timeline').oninput = () => { seek(Number($('timeline').value)); setRunning(false); };
  $('step').onclick = () => jumpToStage((stageIndex + 1) % stages.length);
  $('reset').onclick = () => { seek(0); setRunning(false); };
  $('play').onclick = () => {
    if (!running && time >= duration) seek(0);
    setRunning(!running);
  };
  // 用户一旦自己拖动视角，就中断当前飞行，避免和手动操作抢相机。
  controls.addEventListener('start', () => { flight = undefined; });

  const pointer = new T.Vector2();
  const ray = new T.Raycaster();
  let down;
  renderer.domElement.onpointerdown = event => { down = [event.clientX, event.clientY]; };
  renderer.domElement.onpointerup = event => {
    if (!down || Math.hypot(event.clientX - down[0], event.clientY - down[1]) > 5) return;
    pointer.set(event.clientX / innerWidth * 2 - 1, 1 - event.clientY / innerHeight * 2);
    ray.setFromCamera(pointer, camera);
    const hit = ray.intersectObjects(pickable.filter(mesh => mesh.visible), false)[0];
    if (!hit) return;
    selection = hit.object;
    const code = modelByMesh.get(selection);
    selectedStation = code ?? selectable.get(selection) ?? 'all';
    $('equipment').value = selectedStation;
    $('partName').textContent = code ? modelDevices[code].label : selection.userData.CAD_Label || selection.name;
    if (visibility.isolated) applyVisibility();
    updateDeviceLive();
  };
  renderer.domElement.ondblclick = () => { if (selection) fit([selection]); };
}

function updateExhaustFans(now) {
  if (!visibility.shell || visibility.isolated || now - lastFanFrame < FAN_FRAME_INTERVAL_MS) return;
  camera.updateMatrixWorld();
  fanFrustum.setFromProjectionMatrix(viewProjection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  const angle = (now % FAN_TURN_MS) / FAN_TURN_MS * Math.PI * 2;
  lastFanFrame = now;
  for (const { bounds, rotors } of exhaustFans) {
    if (!fanFrustum.intersectsSphere(bounds)) continue;
    for (const { part, initialRotation } of rotors) {
      part.quaternion.copy(initialRotation);
      part.rotateX(angle);
    }
    dirty = true;
  }
}

function frame(now) {
  frameId = requestAnimationFrame(frame);
  if (document.hidden) { lastFrame = undefined; return; }
  applyLiveRunState();
  if (running) {
    const delta = lastFrame === undefined ? 0 : Math.min((now - lastFrame) / 1000, .12);
    seek(time + delta * speed * liveSpeedFactor());
    if (time >= duration) setRunning(false);
  }
  lastFrame = now;
  updateFlight(now);
  controls.update();
  updateExhaustFans(now);
  if (dirty) {
    layoutTwinBadges();
    renderer.render(scene, camera);
    dirty = false;
  }
}

async function init() {
  renderer = new T.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  renderer.setSize(innerWidth, innerHeight);
  renderer.toneMapping = T.ACESFilmicToneMapping;
  $('viewport').append(renderer.domElement);
  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.maxPolarAngle = Math.PI * .49;
  controls.minDistance = .2;
  controls.maxDistance = 110;
  controls.addEventListener('change', () => { dirty = true; });
  const environment = new RoomEnvironment();
  const pmrem = new T.PMREMGenerator(renderer);
  const environmentTarget = pmrem.fromScene(environment, .025);
  scene.environment = environmentTarget.texture;
  environment.dispose();
  pmrem.dispose();
  hemisphereLight = new T.HemisphereLight('#dce9f5', '#647b89', 1.25);
  scene.add(hemisphereLight);
  keyLight = new T.DirectionalLight('#eef7ff', 1.8);
  keyLight.position.set(5, 10, 8);
  scene.add(keyLight);
  applyTheme(currentTheme);

  const loader = new GLTFLoader();
  const response = await fetch(MODEL_RELEASE + 'manifest.json', { cache: 'no-cache' });
  if (!response.ok) throw new Error('找不到 v43 资源清单');
  const { modelHash } = await response.json();
  if (!/^[a-f0-9]{64}$/.test(modelHash)) throw new Error('v43 资源清单无效');
  const [asset, hallAsset, rearWallAsset] = await Promise.all([
    loader.loadAsync(MODEL_RELEASE + 'factory.glb?v=' + modelHash, event => {
      if (event.total) {
        const percent = Math.min(100, Math.round(event.loaded / event.total * 100));
        $('loadText').textContent = percent < 100 ? '正在下载 v43 模型 ' + percent + '%' : '正在解析 v43 模型和动画';
        $('loadbar').style.width = percent + '%';
      }
    }),
    loader.loadAsync(HALL_MODEL),
    loader.loadAsync(REAR_WALL_MODEL),
  ]);
  const workpiece = asset.animations.find(clip => clip.name === WORKPIECE_CLIP);
  if (!workpiece) throw new Error('模型缺少工件全流程动画');
  processDuration = Math.round((workpiece.duration - FIRST_FRAME) * 24) / 24;

  prepareProduction(asset, hallAsset);
  production = asset.scene;
  fitInspectionStation(T, production);
  hall = hallAsset.scene;
  prepareSchemeBHall(T, hall);
  exhaustFans = prepareExhaustFans(T, hall, rearWallAsset.scene.getObjectByName('hall_back').geometry);
  fitReviewedProductionHall(T, hall);
  prepareHallVisibility(hall);
  // Fan bounds are cached by prepareExhaustFans before the reviewed wall moves.
  for (const fan of exhaustFans) fan.bounds.center.copy(fan.rotors[0].part.getWorldPosition(new T.Vector3()));
  scene.add(hall, production);
  registerMeshes(asset);
  vision = createVisionScan(T, {
    production,
    sample: seconds => {
      mainClock?.seek(T.MathUtils.clamp(seconds, 0, processDuration));
      const workpieceObject = production.getObjectByName(WORKPIECE_OBJECT);
      if (!workpieceObject) return null;
      workpieceObject.updateWorldMatrix(true, false);
      return workpieceObject.getWorldPosition(new T.Vector3());
    },
  });

  const knownTargets = new Set();
  production.traverse(object => knownTargets.add(object.name));
  const productionClips = asset.animations.filter(clip => clip.tracks.every(track => {
    const nodeName = T.PropertyBinding.parseTrackName(track.name).nodeName;
    return knownTargets.has(nodeName);
  }));
  auxiliaryDuration = Math.round((Math.max(...productionClips.map(clip => clip.duration)) - FIRST_FRAME) * 24) / 24;
  const [mainClips, auxiliaryClips] = [[], []];
  for (const clip of productionClips) {
    (clip.duration - FIRST_FRAME > processDuration + .1 ? auxiliaryClips : mainClips).push(clip);
  }
  mainClock = createClock(production, mainClips);
  auxiliaryClock = createClock(production, auxiliaryClips);
  $('animationRange').disabled = auxiliaryDuration <= processDuration;
  for (const id of ['play', 'reset', 'timeline', 'equipment']) $(id).disabled = false;
  controlsEnabled = true;
  renderTwinModeUI();
  bindControls();
  useAnimationRange(false);
  const requestedDevice = new URLSearchParams(location.search).get('device');
  if (deviceMeshes.has(requestedDevice)) {
    selectStation(requestedDevice);
    focusSelection();
  }
  $('loading').remove();
  const assetInfo = { type: 'continuous-twin-ready', version: 'v43', clips: productionClips.length, duration, auxiliaryDuration };
  console.info('CELL_READY', JSON.stringify(assetInfo));
  parent.postMessage(assetInfo, location.origin);
  requestTwinState();
  frameId = requestAnimationFrame(frame);

  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
    dirty = true;
  });
  addEventListener('pagehide', event => {
    if (event.persisted) return;
    cancelAnimationFrame(frameId);
    mainClock.dispose();
    auxiliaryClock.dispose();
    controls.dispose();
    vision?.dispose();
    const textures = new Set();
    const materials = new Set();
    const geometries = new Set();
    for (const mesh of renderables) {
      geometries.add(mesh.geometry);
      for (const material of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) materials.add(material);
    }
    for (const material of materials) {
      for (const value of Object.values(material)) if (value?.isTexture) textures.add(value);
    }
    geometries.forEach(geometry => geometry.dispose());
    materials.forEach(material => material.dispose());
    textures.forEach(texture => texture.dispose());
    environmentTarget.dispose();
    renderer.dispose();
  }, { once: true });
}

$('retryModel').onclick = () => location.reload();

// ---------------------------------------------------------------------------
// 实时数据桥接：父页面（Vue）通过 postMessage 推送后端快照。
// 协议版本 1，字段白名单在 apps/web/src/twin/bridge.js 中与父页面共用。
// 没有快照时页面保持原有的模型动画演示，不伪造任何状态。
// ---------------------------------------------------------------------------
const TWIN_PROTOCOL_VERSION = 1;
const twinState = { snapshot: null, receivedAt: 0, connected: false, lineStatus: 'OFFLINE', devices: new Map() };
const twinParams = new URLSearchParams(location.search);
let twinForced = twinParams.get('live') === '1' ? 'live' : (twinParams.get('demo') === '1' ? 'demo' : null);
let controlsEnabled = false;

/**
 * 当前展示模式：
 *   live    实时数据（后端快照有效）
 *   demo    演示动画（无快照，或手动切换/强制 ?demo=1）
 *   offline 强制实时但后端不可用，或实时数据中断
 */
function currentTwinMode() {
  if (twinForced === 'demo') return 'demo';
  if (!twinState.snapshot) return twinForced === 'live' ? 'offline' : 'demo';
  const mode = resolveTwinMode(twinState.snapshot, Date.now());
  if (mode === 'live') return 'live';
  return twinForced === 'live' ? 'offline' : mode;
}

function setUrlFlag(flag) {
  try {
    const url = new URL(location.href);
    url.searchParams.delete('live');
    url.searchParams.delete('demo');
    if (flag) url.searchParams.set(flag, '1');
    history.replaceState(null, '', url);
  } catch (error) {
    /* file:// 等环境忽略 */
  }
}

function renderTwinModeUI() {
  const mode = currentTwinMode();
  const toggle = $('liveToggle');
  const banner = $('liveBanner');
  if (toggle) {
    toggle.dataset.mode = mode;
    toggle.setAttribute('aria-pressed', String(mode === 'live'));
    const text = $('liveModeText');
    if (text) text.textContent = mode === 'live' ? '实时数据' : (mode === 'offline' ? '实时不可用' : '演示动画');
    toggle.title = mode === 'live' ? '当前显示后端实时数据，点击切回演示动画' : '点击尝试连接后端实时数据';
  }
  if (banner) {
    if (mode === 'live') {
      banner.hidden = true;
    } else {
      banner.hidden = false;
      banner.dataset.mode = mode;
      banner.textContent = mode === 'demo'
        ? (twinForced === 'live' ? '实时数据不可用：后端未连接，请确认后端与模拟器已启动。' : '演示动画 · 未连接设备数据，页面不显示任何伪造数值。')
        : '实时数据已中断（后端断连或遥测超时），已暂停自动播放。';
    }
  }
  if (controlsEnabled) {
    const locked = mode === 'live';
    for (const id of ['play', 'step', 'reset', 'timeline']) {
      const el = $(id);
      if (el) el.disabled = locked;
    }
  }
}

function twinLiveMode() {
  return currentTwinMode() === 'live';
}

/** 实时模式下由后端状态决定播放/暂停；演示模式保持用户手动控制。 */
function applyLiveRunState() {
  if (!twinState.snapshot) return;
  const mode = currentTwinMode();
  if (mode === 'live') {
    const shouldRun = isLineRunning(twinState.snapshot);
    if (shouldRun !== running) setRunning(shouldRun);
    return;
  }
  if (mode !== 'demo' && running) setRunning(false);
}

/** 动画倍速：实时模式按输送速度缩放，其他模式保持 1×。 */
function liveSpeedFactor() {
  if (currentTwinMode() !== 'live') return 1;
  return Math.max(0.2, animationSpeedFactor(twinState.snapshot, 1.6, Date.now()));
}

function isValidTwinSnapshot(payload) {
  return Boolean(payload)
    && typeof payload === 'object'
    && payload.v === TWIN_PROTOCOL_VERSION
    && typeof payload.connected === 'boolean'
    && Array.isArray(payload.devices);
}

function requestTwinState() {
  try {
    parent.postMessage({ type: 'twin-request' }, location.origin);
  } catch (error) {
    console.warn('[twin] 请求实时数据失败', error);
  }
}

function applyTwinSnapshot(payload) {
  const devices = new Map();
  for (const device of payload.devices) {
    if (!device || typeof device.code !== 'string' || !device.code) continue;
    devices.set(device.code, device);
  }
  twinState.snapshot = payload;
  twinState.receivedAt = Date.now();
  twinState.connected = payload.connected;
  twinState.lineStatus = payload.lineStatus || 'OFFLINE';
  twinState.devices = devices;
  updateTwinBadges();
  renderTwinHud();
  renderTwinModeUI();
  try {
    parent.postMessage({ type: 'twin-ack', ts: twinState.receivedAt }, location.origin);
  } catch (error) {
    console.warn('[twin] 回执失败', error);
  }
}

addEventListener('message', event => {
  if (event.origin !== location.origin) return;
  const data = event.data;
  if (!data || typeof data !== 'object') return;
  if (data.type !== 'twin-snapshot') return;
  if (!isValidTwinSnapshot(data.payload)) {
    console.warn('[twin] 忽略非法快照');
    return;
  }
  try {
    applyTwinSnapshot(data.payload);
  } catch (error) {
    console.warn('[twin] 应用实时快照失败', error);
  }
});

// ---------------------------------------------------------------------------
// 工位状态灯：每个工位上方漂浮一块状态牌，颜色/文字来自后端快照。
// 没有快照（演示模式）时全部隐藏，不遮挡原模型动画。
// ---------------------------------------------------------------------------
const twinBadges = new Map();

// 每个有实体模型的设备一块状态牌（三台机械臂共用一个遥测码，但各自独立显示）。
const TWIN_BADGE_SPECS = [
  { key: 'FEEDER_001', code: 'FEEDER_001', label: '托盘阵列上料机', match: /^GG-ASM_AF0_ASM/, anchor: 0.72 },
  { key: 'CONVEYOR_001', code: 'CONVEYOR_001', label: '滚筒输送线（16 段）', match: /^滚筒输送线_16段/, anchor: 0.38 },
  { key: 'MOTOR_001', code: 'MOTOR_001', label: '立式铣削中心', match: /^(?:21-000|GS-260MS_)/, anchor: 0.66 },
  { key: 'ROBOT_A', code: 'ROBOT_001', label: '六轴机械臂（A·上料）', match: /^六轴机械手装配体$/, anchor: 0.52 },
  { key: 'ROBOT_C', code: 'ROBOT_001', label: '六轴机械臂（C·加工）', match: /^六轴机械手装配体003$/, anchor: 0.52 },
  { key: 'ROBOT_B', code: 'ROBOT_001', label: '六轴机械臂（B·检测）', match: /^六轴机械手装配体001$/, anchor: 0.52 },
  { key: 'VISION_001', code: 'VISION_001', label: '在线视觉复核单元', match: /^AQA-021/, anchor: 0.62 },
  { key: 'STOPPER_001', code: 'CONVEYOR_001', label: '气动挡停（近端）', match: /^GATE_STOPPER$/, anchor: 0.55 },
  { key: 'STOPPER_002', code: 'CONVEYOR_001', label: '气动挡停（视觉工位）', match: /^GATE_STOPPER_VIS$/, anchor: 0.55 },
];
let showTwinBadges = true;

function findBadgeRoots(spec) {
  const direct = [];
  const nested = [];
  production.traverse(object => {
    if (object.isMesh || !spec.match.test(object.name)) return;
    (object.parent === production ? direct : nested).push(object);
  });
  return direct.length ? direct : nested;
}

function ensureTwinBadges() {
  const layer = $('twinBadges');
  if (!layer || !production || twinBadges.size) return;
  for (const spec of TWIN_BADGE_SPECS) {
    let roots = findBadgeRoots(spec);
    if (spec.pick && roots.length) {
      const picked = roots.filter(root => spec.pick.test(root.name));
      if (picked.length) roots = picked;
    }
    const [root] = roots;
    if (!root) continue;
    const box = new T.Box3().setFromObject(root);
    if (box.isEmpty()) continue;
    const anchor = box.getCenter(new T.Vector3());
    const size = box.getSize(new T.Vector3());
    anchor.y = box.min.y + size.y * (spec.anchor ?? 0.7);
    const el = document.createElement('div');
    el.className = 'twin-badge';
    el.hidden = true;
    const dot = document.createElement('i');
    const name = document.createElement('b');
    const stateText = document.createElement('small');
    el.append(dot, name, stateText);
    layer.append(el);
    twinBadges.set(spec.key, { el, anchor, spec, name, stateText });
  }
  console.info('[twin] 状态牌', [...twinBadges.keys()]);
}

/** HUD：只展示后端快照里的真实值，没有快照时整块隐藏。 */
function renderTwinHud() {
  const block = $('liveBlock');
  if (!block) return;
  const snapshot = twinState.snapshot;
  if (!snapshot || twinState.devices.size === 0) {
    block.hidden = true;
    return;
  }
  block.hidden = false;
  const stale = isSnapshotStale(snapshot, Date.now());
  $('liveSource').textContent = !twinState.connected ? '后端未连接' : (stale ? '后端已连接 · 数据超时' : '后端 /ws · MQTT 遥测');
  $('liveUpdated').textContent = snapshot.ts ? new Date(snapshot.ts).toLocaleTimeString('zh-CN', { hour12: false }) : '--';
  const rows = hudRows(snapshot).filter(row => row.modeled);
  const running = rows.filter(row => row.status === 'RUNNING').length;
  const abnormal = rows.filter(row => ['FAULT', 'ALARM', 'INTERLOCK'].includes(row.status)).length;
  const staleCount = rows.filter(row => row.label === '遥测超时').length;
  $('liveSummary').textContent = `${rows.length} 台 · 运行 ${running} · 异常 ${abnormal}${staleCount ? ` · 超时 ${staleCount}` : ''}`;
  const list = $('liveList');
  list.textContent = '';
  for (const row of rows) {
    const item = document.createElement('li');
    const dot = document.createElement('i');
    dot.style.background = row.color;
    const name = document.createElement('b');
    name.textContent = row.name;
    name.title = row.code;
    const meta = document.createElement('small');
    meta.textContent = row.code + ' · ' + row.label;
    item.append(dot, name, meta);
    list.append(item);
  }
  updateDeviceLive();
}

function updateTwinBadges() {
  ensureTwinBadges();
  const layer = $('twinBadges');
  if (layer) layer.classList.toggle('hidden', !showTwinBadges);
  const states = deviceStates(twinState.snapshot);
  for (const entry of twinBadges.values()) {
    const state = states[entry.spec.code];
    if (!state || !showTwinBadges) {
      entry.el.hidden = true;
      continue;
    }
    entry.el.hidden = false;
    entry.el.style.setProperty('--badge', state.color);
    entry.name.textContent = entry.spec.label;
    entry.stateText.textContent = `${state.label} · ${entry.spec.code}`;
  }
  dirty = true;
  layoutTwinBadges();
}

/** 屏幕投影 + 矩形避让：重叠的状态牌自动上下错开，不遮挡彼此。 */
function layoutTwinBadges() {
  const layer = $('twinBadges');
  if (!layer || layer.classList.contains('hidden')) return;
  const width = innerWidth, height = innerHeight;
  const items = [];
  for (const entry of twinBadges.values()) {
    const { el, anchor } = entry;
    if (el.hidden) continue;
    const projected = anchor.clone().project(camera);
    if (projected.z > 1 || projected.z < -1) { el.style.opacity = '0'; continue; }
    const x = (projected.x * .5 + .5) * width;
    const y = (-projected.y * .5 + .5) * height;
    if (x < -120 || x > width + 120 || y < -60 || y > height + 60) { el.style.opacity = '0'; continue; }
    el.style.opacity = '1';
    items.push({ el, x, y, w: el.offsetWidth || 170, h: el.offsetHeight || 26 });
  }
  for (let pass = 0; pass < 4; pass += 1) {
    for (let i = 0; i < items.length; i += 1) {
      for (let j = i + 1; j < items.length; j += 1) {
        const a = items[i], b = items[j];
        const minX = (a.w + b.w) / 2 + 8;
        const minY = (a.h + b.h) / 2 + 6;
        const dx = Math.abs(a.x - b.x), dy = Math.abs(a.y - b.y);
        if (dx >= minX || dy >= minY) continue;
        const push = (minY - dy) / 2 + 1;
        if (b.y >= a.y) { b.y += push; a.y -= push; } else { b.y -= push; a.y += push; }
      }
    }
  }
  for (const item of items) {
    item.y = Math.min(height - 30, Math.max(84, item.y));
    item.el.style.left = item.x + 'px';
    item.el.style.top = item.y + 'px';
  }
}

setInterval(() => { renderTwinHud(); renderTwinModeUI(); }, 1000);
$('liveToggle')?.addEventListener('click', () => {
  const mode = currentTwinMode();
  if (mode === 'live') {
    twinForced = 'demo';
    setUrlFlag('demo');
  } else {
    twinForced = 'live';
    setUrlFlag('live');
    requestTwinState();
  }
  renderTwinModeUI();
  renderTwinHud();
  dirty = true;
});
$('badges')?.addEventListener('click', () => {
  showTwinBadges = !showTwinBadges;
  toggleState('badges', showTwinBadges);
  updateTwinBadges();
  dirty = true;
});
renderTwinModeUI();
init().catch(showError);
