import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { fitChuckHandoff, fitCncTableSupport, restoreCncMotion, seatCncWorkpiece } from './cnc-motion.mjs';
import { createRenderFX, configureShadowLight, markShadows, readRenderOptions } from './v43-render-fx.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { installDeliveredRoof, prepareExhaustFans, prepareSchemeBHall } from './hall-layout.js';
import { fitReviewedProductionHall } from './hall-production-fit.js';
import { mountHallSafetySigns } from './hall-safety-signs.js';
import { prepareHallVisibility, updateHallVisibility } from './hall-visibility.js';
import { fitInspectionStation } from './v43-inspection.js';
import { createVisionScan } from './v43-vision-scan.js';
import { BATCH_SIZE, createWarehouse, openWarehouseRoom, warehouseCycle, WAREHOUSE_CAPACITY, RESERVE_CAPACITY } from './warehouse-motion.js';
import { TELEMETRY_GROUPS, groupStates, deviceStates, productionClock, isSnapshotStale, statusLabel, hudRows } from './twin-state.mjs';

const FIRST_FRAME = 1 / 24;
const WORKPIECE_CLIP = 'PART_009-R10C05_全流程';
const MODEL_RELEASE = './releases/v46/';
const HALL_MODEL = './factory-hall-active.glb?v=5d58f61c';
const REAR_WALL_MODEL = './hall-back-fan-opening.glb';
const HALL_SLOGANS = './hall-slogans.glb?v=2';
const FAN_FRAME_INTERVAL_MS = 1000 / 24;
const FAN_TURN_MS = 1000;

const stations = {
  feeder: { label: '机械臂上料', match: /^(?:六轴机械手装配体$|TRAY_|GG-ASM_AF0_ASM)/ },
  conveyor: { label: '主线输送', match: /^滚筒输送线_16段/ },
  machining: { label: '夹持与机床加工', match: /^(?:六轴机械手装配体003|GS-260MS_|FIX_|DOOR_Pivot|21-)/ },
  warehouse: { label: '成品搬运入库' },
  inspection: { label: '视觉检测与出料', match: /^(?:六轴机械手装配体001|AQA-021|GATE_STOPPER_VIS|VIS_SCAN_LINE)/ },
  air: { label: '气源与阀组', match: /^(?:AIR_STATION_|Valve_4|Service_Piston_)/ },
  fire: { label: '消防设施', match: /^(?:6-4消火栓|FIRE_EXTINGUISHER_|FIRE_HYDRANT_)/ },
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
  AMR_001: { label: '成品搬运机器人' },
  TRAY_LIFT_001: { label: '空盘升降架' },
  TRAY_OUT_001: { label: '成品出料托盘' },
  WAREHOUSE_001: { label: '成品仓库' },
  SAFETY_001: { label: '急停柱、隔离围栏与防撞柱', match: /^(?:ESTOP_POST_00[12]$|安全 · 急停隔离围栏$|安全 · 防撞柱螺栓(?:\.\d{3})?$)/ },
};
const equipmentGroups = [
  { label: '生产设备', keys: ['FEEDER_001', 'CONVEYOR_001', 'CNC_001', 'VISION_001'] },
  { label: '机械臂', keys: ['ROBOT_001', 'ROBOT_002', 'ROBOT_003'] },
  { label: '成品物流', keys: ['TRAY_OUT_001', 'TRAY_LIFT_001', 'AMR_001', 'WAREHOUSE_001'] },
  { label: '辅助与安全设施', keys: ['STOPPER_001', 'STOPPER_002', 'air', 'SAFETY_001', 'fire'] },
];
const productionStages = [
  { start: 0, label: '机械臂上料', station: 'feeder' },
  { start: 6, label: '滚筒输送', station: 'conveyor' },
  { start: 13.75, label: '取件与加工', station: 'machining' },
  { start: 55.6, label: '回送输送', station: 'conveyor' },
  { start: 62.2, label: '检测与出料', station: 'inspection' },
];

const auxiliaryStages = [{ start: 0, label: '气源与辅助设备', station: 'air' }];
let workpieceStages = productionStages;
let stages = workpieceStages;

const $ = id => document.getElementById(id);
const overviewPreview = document.documentElement.classList.contains('embed-view');
const monitorPreview = overviewPreview && new URLSearchParams(location.search).get('monitor') === '1';
if (monitorPreview) document.documentElement.classList.add('monitor-preview');
const scene = new T.Scene();
scene.background = overviewPreview ? null : new T.Color('#182a34');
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
  scene.background?.set(light ? '#dfe8f0' : '#182a34');
  scene.fog.color.set(light ? '#dfe8f0' : '#182a34');
  if (hemisphereLight) hemisphereLight.intensity = light ? 2.4 : 1.25;
  if (keyLight) keyLight.intensity = light ? 2.5 : 1.8;
  if (renderer) renderer.toneMappingExposure = light ? 1.05 : 1;
  dirty = true;
}
addEventListener('message', event => {
  if (event.origin !== location.origin) return;
  if (monitorPreview && event.source === parent && event.data?.type === 'twin-overview-focus' && controlsEnabled) {
    const { device } = event.data;
    if (device === undefined) home();
    else if (device === 'VISION_001') focusVision();
    else if (deviceMeshes.has(device)) {
      vision?.setOpen(false);
      selectStation(device);
      const frame = device === 'AMR_001' || device === 'WAREHOUSE_001' || device === 'TRAY_LIFT_001'
        ? deviceFocusFrame(device) : frameOf(deviceMeshes.get(device), new T.Vector3(.28, .66, 1), 1.12);
      if (matchMedia('(prefers-reduced-motion: reduce)').matches) applyCameraFrame(frame);
      else flyTo(frame);
    }
    return;
  }
  if (event.data?.type === 'twin-theme') applyTheme(event.data.theme === 'light' ? 'light' : 'dark');
});
const camera = new T.PerspectiveCamera(42, innerWidth / innerHeight, 0.025, 260);
camera.position.set(20, 16, 23);
let renderer;
let renderFX = null;
let fxOptions = { composer: false, shadows: false, ao: false, bloom: false };
let controls;
let production;
let hall;
let running = false;
let speed = 1;
let time = 0;
let processDuration = 0;
let demoRuntime = 0;
let warehouse;
let warehouseReadout;
let warehouseReadoutKey;
let trackingWarehouse = false;
let auxiliaryDuration = 0;
let duration = 0;
let lastFrame;
let publishedCycle = '';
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
let lastFanAngle;
const fanFrustum = new T.Frustum();
const viewProjection = new T.Matrix4();
const renderables = [];
const pickable = [];
const selectable = new Map();
const deviceMeshes = new Map();
const modelByMesh = new Map();
const stationMeshes = new Map();
const equipmentButtons = new Map();
const conveyorBatches = new Set();
const visibility = { shell: true, cutaway: true, showRoof: false, isolated: false };

function showError(error) {
  console.error('v46 模型加载失败', error);
  $('loading').querySelector('h2').textContent = '三维车间加载失败';
  $('loadText').textContent = '首次启动请在 apps/web 执行 npm run models:prepare，生成模型后重新加载。';
  $('retryModel').hidden = false;
  parent.postMessage({ type: 'continuous-twin-error', message: 'v46 模型加载失败' }, location.origin);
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
    // v46-blend office/warehouse refinements (S12-S26 prefix groups: canopy, windows,
    // doors, ceiling, parapet, lamps, signage ...), the roller doors and the S40/S42
    // wall slogans only exist in the production GLB; the page hall is
    // factory-hall-active.glb (scaled 0.68/0.70), so keeping them makes old (hall asset)
    // and new (production) architecture overlap. Slogans ship separately as hall-slogans.glb.
    // The S43 roof additions also use the production export's unfitted hall coordinates.
    if ((hasOfficeSign && name === 'Text') || hallNames.has(stem(name)) ||
      /^(?:S43_(?:gutter_|monitor_curbs|roof_ribs_))/.test(name) ||
      /^(?:S1[2-9]_|S2[0-6]_|DOOR_PIVOT_S6$|仓门|卷帘门|Slogan_)/.test(name) ||
      /^(?:6-4消火栓|FIRE_HYDRANT|FIRE_EXTINGUISHER|Hall_Fan_|RF3_|SB_|EM5_|完整环氧地坪|厂房基础地坪|roof_seam|office_(?:frame|mullion|window))/.test(name)) {
      root.removeFromParent();
    }
  }
  // The overview deck has its own footprint. Keep the full workshop markings
  // in the dedicated workbench, where their extent is visible.
  if (monitorPreview) {
    for (const root of [...asset.scene.children]) {
      if (/^(?:人员疏散通道|人行导向|通道边线|地坪切缝)/.test(rawName(asset, root))) root.removeFromParent();
    }
  }
  // The current hall carries the reviewed symmetric fire fixtures. Legacy
  // hydrants and extinguishers are excluded above to avoid duplicate equipment.
}

function fitMachiningArm(asset) {
  const arm = asset.scene.children.find(root => modelDevices.ROBOT_002.match.test(rawName(asset, root)));
  const elbow = arm?.getObjectByName('RIG_C_ELBOW');
  const forearm = elbow?.children.find(node => rawName(asset, node) === 'CHX3_J3_FOREARM.002');
  if (!forearm) return;

  // These bearings fit the forearm's rotary flange in the exported CAD pose.
  // Keeping them on the boom makes them leave the flange as the elbow rotates.
  const [outerBearing, innerBearing] = ['CHX-3轴承1-1.002', 'CHX-3轴承1-2.002']
    .map(name => elbow.parent.children.find(node => rawName(asset, node) === name));
  if (!outerBearing || !innerBearing) return;
  forearm.attach(outerBearing);
  forearm.attach(innerBearing);

  // Seat the outer bearing farther inside the flange to clear the linkage
  // at full elbow travel. Use the bearing centers to preserve coaxiality.
  const shaftAxis = innerBearing.position.clone().sub(outerBearing.position).normalize();
  outerBearing.position.addScaledVector(shaftAxis, .03);
}

function retimePickupStopper(clips) {
  const clip = clips.find(candidate => candidate.name === 'GATE_Blade动作');
  const track = clip?.tracks.find(candidate => candidate.name === 'GATE_Blade.position');
  if (track?.times.length !== 6 || Math.abs(track.times[3] - 430 / 24) > .001 ||
      Math.abs(track.times[4] - 448 / 24) > .001) return;

  // Keep the stop for the arriving part. Lower the blade before the fingers
  // reach it, preserving the exported easing and the rest of the timeline.
  track.times[3] -= 2.5;
  track.times[4] -= 2.5;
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

function batchConveyor(asset) {
  const root = production.getObjectByName('滚筒输送线_16段');
  if (!root) return;
  const animated = new Set(asset.animations.flatMap(clip =>
    clip.tracks.map(track => T.PropertyBinding.parseTrackName(track.name).nodeName)));
  root.updateWorldMatrix(true, true);
  const inverse = root.matrixWorld.clone().invert();
  const groups = new Map();
  root.traverse(mesh => {
    if (!mesh.isMesh || Array.isArray(mesh.material) || mesh.material.transparent ||
        mesh.isSkinnedMesh || mesh.isInstancedMesh || mesh.morphTargetInfluences) return;
    for (let object = mesh; object && object !== production; object = object.parent) {
      if (animated.has(object.name) || !object.visible || object.userData.Hall_Layer) return;
    }
    const key = mesh.geometry.id + '/' + mesh.material.id;
    const parts = groups.get(key) ?? [];
    parts.push(mesh);
    groups.set(key, parts);
  });

  const matrix = new T.Matrix4();
  for (const parts of groups.values()) {
    if (parts.length < 2) continue;
    const source = parts[0];
    const batch = new T.InstancedMesh(source.geometry, source.material, parts.length);
    batch.name = source.name;
    batch.castShadow = source.castShadow;
    batch.receiveShadow = source.receiveShadow;
    for (const [index, mesh] of parts.entries()) {
      batch.setMatrixAt(index, matrix.multiplyMatrices(inverse, mesh.matrixWorld));
      mesh.layers.set(1); // Retain original mesh picking and per-part focus.
    }
    batch.computeBoundingBox();
    batch.computeBoundingSphere();
    root.add(batch);
    conveyorBatches.add(batch);
  }
}

function registerMeshes(asset) {
  const deviceRoots = new Map();
  for (const root of production.children) {
    const name = rawName(asset, root);
    const isWallAirStation = /^AIR_STATION_00[1-3]$/.test(name);
    if (isWallAirStation || name === 'TRASH_BIN_001') {
      root.userData.Hall_Layer = 'services';
      if (isWallAirStation) root.userData.Equipment_ID = 'air';
      prepareHallVisibility(root);
    }
    const device = Object.entries(modelDevices).find(([, entry]) => entry.match?.test(name))?.[0];
    if (device) deviceRoots.set(root, device);
  }
  production.traverse(mesh => {
    if (!mesh.isMesh) return;
    renderables.push(mesh);
    if (mesh.isInstancedMesh) return;
    pickable.push(mesh);
    let parent = mesh;
    while (parent.parent !== production) parent = parent.parent;
    const device = deviceRoots.get(parent);
    if (device) {
      if (!deviceMeshes.has(device)) deviceMeshes.set(device, []);
      deviceMeshes.get(device).push(mesh);
      modelByMesh.set(mesh, device);
    }
    const station = Object.entries(stations).find(([, entry]) => entry.match?.test(parent.name))?.[0];
    if (!station) return;
    const objects = stationMeshes.get(station) || [];
    objects.push(mesh);
    stationMeshes.set(station, objects);
    selectable.set(mesh, station);
  });
  hall.traverse(mesh => {
    if (mesh.isMesh) renderables.push(mesh);
  });
}

function equipmentName(key) {
  return modelDevices[key]?.label ?? stations[key]?.label ?? '整线全景';
}

function renderEquipmentList() {
  function createButton(key) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'equipment-choice';
    button.setAttribute('aria-pressed', String(key === selectedStation));
    button.textContent = equipmentName(key);
    button.onclick = () => {
      cancelFollowing();
      if (key === 'all') home();
      else {
        selectStation(key);
        focusSelection();
      }
    };
    equipmentButtons.set(key, button);
    return button;
  }

  const list = $('equipmentList');
  list.append(createButton('all'));
  for (const { label, keys } of equipmentGroups) {
    const available = keys.filter(key => deviceMeshes.has(key) || stationMeshes.has(key));
    if (!available.length) continue;
    const group = document.createElement('section');
    const title = document.createElement('h3');
    title.textContent = label;
    group.append(title, ...available.map(createButton));
    list.append(group);
  }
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
  return ['feeder', 'conveyor', 'machining', 'inspection', 'warehouse'].flatMap(key => stationMeshes.get(key) ?? []);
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
  for (const batch of conveyorBatches) {
    batch.visible = !visibility.isolated || selectedStation === 'CONVEYOR_001' || selectedStation === 'conveyor';
  }
  updateHallVisibility(renderables, { ...visibility, selectedKey: selectedStation });
  if (warehouse) {
    warehouse.layout.walls.visible = !visibility.isolated && (visibility.shell || monitorPreview);
    warehouse.layout.panels.visible = !visibility.isolated && visibility.shell && !visibility.cutaway;
    warehouse.dock.visible = !visibility.isolated || ['AMR_001', 'TRAY_LIFT_001', 'TRAY_OUT_001'].includes(selectedStation);
    warehouse.robot.visible = !visibility.isolated || selectedStation === 'AMR_001';
    warehouse.storage.visible = !visibility.isolated || selectedStation === 'WAREHOUSE_001';
    warehouse.setPartVisibility(!visibility.isolated || ['AMR_001', 'TRAY_OUT_001'].includes(selectedStation));
  }
  toggleState('shell', visibility.shell);
  toggleState('roof', visibility.showRoof);
  toggleState('cutaway', visibility.cutaway);
  toggleState('isolate', visibility.isolated);
  $('isolate').disabled = selectedStation === 'all' && !selection;
  $('restoreVisibility').hidden = !visibility.isolated;
  $('isolate').textContent = visibility.isolated ? '退出隔离' : '隔离查看';
  dirty = true;
}

function updateEquipmentDetails() {
  const name = equipmentName(selectedStation);
  for (const [key, button] of equipmentButtons) {
    button.setAttribute('aria-pressed', String(key === selectedStation));
  }
  const meshes = deviceMeshes.get(selectedStation) ?? stationMeshes.get(selectedStation) ?? pickable;
  $('equipmentSelection').textContent = name;
  $('inspectedEquipment').textContent = selectedStation === 'all' ? '整线概览' : name;
  $('equipmentMeshCount').textContent = meshes.length.toLocaleString('zh-CN');
  $('partName').textContent = selection?.userData.CAD_Label || selection?.name || '未选择';
}

function selectStation(key) {
  if (key !== 'AMR_001') trackingWarehouse = false;
  selectedStation = key;
  selection = undefined;
  visibility.isolated = false;
  applyVisibility();
  updateEquipmentDetails();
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

const previewDevices = ['FEEDER_001', 'CONVEYOR_001', 'CNC_001', 'ROBOT_001', 'ROBOT_002', 'ROBOT_003', 'VISION_001'];

function previewEquipment() {
  const equipment = previewDevices.flatMap(code => deviceMeshes.get(code) ?? []);
  if (warehouse) equipment.push(warehouse.robot, warehouse.magazine, ...warehouse.racks);
  return equipment;
}

// Collapse the static CAD parts into one mesh per material. The STEP assembly
// keeps individual components, while all eight bays reuse these render meshes.
function batchRackGeometry(rack) {
  rack.updateMatrixWorld(true);
  const byMaterial = new Map();
  rack.traverse(object => {
    if (!object.isMesh) return;
    const geometry = object.geometry.index ? object.geometry.toNonIndexed() : object.geometry.clone();
    geometry.applyMatrix4(object.matrixWorld);
    const group = byMaterial.get(object.material) ?? [];
    group.push(geometry);
    byMaterial.set(object.material, group);
  });
  const result = new T.Group();
  for (const [material, geometries] of byMaterial) {
    const merged = mergeGeometries(geometries);
    if (merged) {
      result.add(new T.Mesh(merged, material));
      geometries.forEach(geometry => geometry.dispose());
    } else {
      for (const geometry of geometries) result.add(new T.Mesh(geometry, material));
    }
  }
  const sourceGeometries = new Set();
  rack.traverse(object => { if (object.isMesh) sourceGeometries.add(object.geometry); });
  sourceGeometries.forEach(geometry => geometry.dispose());
  return result;
}

function installWarehouse() {
  const part = production.getObjectByName('Workpiece_·_料盘件_009-R10C05');
  const outfeed = production.getObjectByName('TRAY_OUT_001');
  const magazine = production.getObjectByName('TRAY_LIFT_001');
  const rackAsset = production.getObjectByName('WAREHOUSE_001');
  const robot = production.getObjectByName('AMR_001');
  const robotAsset = robot?.getObjectByName('Warehouse_AMR_asm');
  if (!part || !outfeed || !magazine || !rackAsset || !robotAsset) throw new Error('v46 模型缺少物流设备');
  const trayPieces = outfeed.children.filter(node => !node.name.startsWith('TRAY_OUT_piece_'))
    .sort((left, right) => Number(right.name === 'TRAY_OUT_TRAY_Plate') - Number(left.name === 'TRAY_OUT_TRAY_Plate'));
  if (trayPieces[0]?.name !== 'TRAY_OUT_TRAY_Plate') throw new Error('v46 模型缺少出料盘底板');
  const layout = openWarehouseRoom(T, hall);
  if (!layout) throw new Error('找不到成品库门洞');
  const outfeedRim = production.children.filter(node => /^STAND_Rim[0-3]$|^S9_台_围框螺栓_/.test(node.name));
  const removed = new Set([layout.originalWall, layout.originalRoom, ...outfeedRim]);
  const logistics = [outfeed, magazine, rackAsset, robot];
  for (const root of logistics) root.traverse(node => removed.add(node));
  for (const list of [pickable, renderables]) {
    for (let i = list.length - 1; i >= 0; i--) {
      if (removed.has(list[i])) list.splice(i, 1);
    }
  }
  mainClock.seek(processDuration);
  const racks = batchRackGeometry(rackAsset);
  racks.position.y = layout.floorY - (rackAsset.userData.floorZ ?? 0);
  for (const root of logistics) root.removeFromParent();
  warehouse = createWarehouse(T, { robotAsset, racks, magazine, part, trayPieces, outfeedRim, layout });
  scene.add(warehouse.group);
  mainClock.seek(0);
  for (const node of [warehouse.robot, warehouse.storage, warehouse.magazine, warehouse.tray]) {
    const meshes = [];
    node.traverse(mesh => { if (mesh.isMesh) meshes.push(mesh); });
    deviceMeshes.set(node.name, meshes);
    for (const mesh of meshes) {
      modelByMesh.set(mesh, node.name);
      pickable.push(mesh);
    }
  }
  stationMeshes.set('warehouse', [warehouse.robot, warehouse.magazine, ...warehouse.racks, ...warehouse.layout.walls.children.filter(object => object.name === '仓门门框')]);
  warehouse.group.traverse(node => {
    if (node.geometry && node.material) renderables.push(node);
  });
  workpieceStages = [...productionStages, { start: processDuration, label: '成品搬运入库', station: 'warehouse' }];
}

function renderWarehouseReadout() {
  const box = $('warehouseStatus');
  if (!warehouseReadout) return;
  box.hidden = false;
  const available = demoMode || Boolean(lineClock());
  const { phase, stored, received, dispatched, filling, reserves, reservePhase } = warehouseReadout;
  $('warehouseFill').textContent = available ? filling + ' / ' + BATCH_SIZE : '—';
  $('warehousePhase').textContent = available ? phase : '等待产线数据';
  $('warehouseReserves').textContent = available ? reserves + ' / ' + RESERVE_CAPACITY : '—';
  $('warehouseReservePhase').textContent = available && reservePhase !== '备盘就绪' ? ' · ' + reservePhase : '';
  $('warehouseStock').textContent = available ? stored + ' / ' + WAREHOUSE_CAPACITY : '—';
  $('warehouseReceived').textContent = available ? String(received) : '—';
  $('warehouseDispatched').textContent = available ? String(dispatched) : '—';
}

function mountMonitorDeck() {
  // The preview is framed before the renderer updates the installed CAD transforms.
  scene.updateMatrixWorld(true);
  const floor = hall.getObjectByName('floor_slab');
  const equipmentBox = new T.Box3();
  for (const mesh of previewEquipment()) equipmentBox.expandByObject(mesh);
  if (warehouse) equipmentBox.union(warehouse.layout.room);
  if (!floor || equipmentBox.isEmpty()) return;

  const floorTop = new T.Box3().setFromObject(floor).max.y;
  const size = equipmentBox.getSize(new T.Vector3());
  const center = equipmentBox.getCenter(new T.Vector3());
  const geometry = new T.BoxGeometry(size.x + 2, .15, size.z + 1.55);
  const material = new T.MeshStandardMaterial({ color: '#466584', roughness: .78, metalness: .18 });
  const deck = new T.Mesh(geometry, material);
  deck.position.set(center.x, floorTop - .075, center.z);
  deck.add(new T.LineSegments(new T.EdgesGeometry(geometry), new T.LineBasicMaterial({ color: '#64a9e8' })));
  scene.add(deck);
  hall.visible = false;
  renderables.push(deck, ...deck.children);
}

function home() {
  vision?.setOpen(false);
  Object.assign(visibility, { shell: !monitorPreview, cutaway: true, showRoof: false });
  selectStation('all');
  if (overviewPreview) {
    const meshes = previewEquipment();
    if (meshes.length) {
      fit(meshes, new T.Vector3(.25, .7, 1), monitorPreview ? 1.16 : 1.04);
      return;
    }
  }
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
  if (code === 'AMR_001') return frameOf([warehouse.robot], new T.Vector3(-.65, .6, 1), 1.12);
  if (code === 'TRAY_OUT_001') return frameOf([warehouse.transferTrack], new T.Vector3(-.32, .60, 1), 1.22);
  if (code === 'TRAY_LIFT_001') {
    const box = new T.Box3().setFromObject(warehouse.magazine).union(new T.Box3().setFromObject(warehouse.transferTrack));
    const direction = new T.Vector3(-.20,.38,1);
    const frame = frameOfBox(box, direction, 1.06);
    const right = new T.Vector3().crossVectors(camera.up, direction).normalize();
    const up = new T.Vector3().crossVectors(direction, right).normalize();
    const offset = right.multiplyScalar(.63).addScaledVector(up, -.26);
    frame.target.add(offset);
    frame.position.add(offset);
    return frame;
  }
  if (code === 'WAREHOUSE_001') {
    const direction = new T.Vector3(.10, 1, .76);
    const frame = frameOf(warehouse.racks, direction, 1.09);
    if (frame && !overviewPreview) {
      const right = new T.Vector3().crossVectors(camera.up, direction).normalize();
      const up = new T.Vector3().crossVectors(direction, right).normalize();
      const offset = right.multiplyScalar(.62).addScaledVector(up, -.91);
      frame.target.add(offset);
      frame.position.add(offset);
    }
    return frame;
  }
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
  if (selectedStation === 'WAREHOUSE_001' && visibility.shell && (!visibility.cutaway || visibility.showRoof)) {
    visibility.cutaway = true;
    visibility.showRoof = false;
    applyVisibility();
  }
  applyCameraFrame(deviceFocusFrame(selectedStation) ?? frameOf(currentObjects()));
}

function visionReading() {
  const snapshot = twinState.snapshot;
  const device = twinState.devices.get('VISION_001');
  if (demoMode || !device || isSnapshotStale(snapshot) || device.stale ||
      !device.ts || isSnapshotStale({ connected: true, ts: device.ts }) || device.status === 'OFFLINE') return null;
  return {
    status: statusLabel(device.status),
    passRate: device.metrics?.passRate,
    cycleTime: device.metrics?.cycleTime,
    defects: device.metrics?.defects,
  };
}

function focusVision() {
  if (!vision) return;
  cancelFollowing();
  selectStation('inspection');
  if (demoMode) {
    if (stages === auxiliaryStages) useAnimationRange(false);
    selectStation('inspection');
    const inspection = stages.find(stage => stage.station === 'inspection');
    const entry = vision.findEntry(inspection.start, processDuration, seconds => mainClock.seek(seconds));
    demoRuntime = Math.max(inspection.start, (entry ?? inspection.start) - .8);
    seekDemoRuntime();
    setRunning(true);
  }
  vision.setOpen(true, visionReading());
  const frame = vision.cameraFrame();
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) applyCameraFrame(frame);
  else flyTo(frame);
  if (overviewPreview) parent.postMessage({ type: 'twin-vision-focus' }, location.origin);
}

function seek(seconds, auxiliarySeconds = seconds, runtime = seconds) {
  time = T.MathUtils.clamp(seconds, 0, duration);
  const mainRange = stages !== auxiliaryStages;
  mainClock?.seek(mainRange ? Math.min(time, processDuration) : 0);
  auxiliaryClock?.seek(auxiliarySeconds);
  vision?.update(time, mainRange);
  if (warehouse) {
    const next = warehouse.update(mainRange ? runtime : 0, processDuration);
    const signature = next.phase + '/' + next.stored + '/' + next.received + '/' + next.filling + '/' + next.reserves + '/' + next.reservePhase;
    if (signature !== warehouseReadoutKey) {
      warehouseReadoutKey = signature;
      warehouseReadout = next;
      renderWarehouseReadout();
    }
  }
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
  if (overviewPreview) {
    const signature = stageIndex + '/' + Math.floor(time * 4);
    if (signature !== publishedCycle && lineClock()) {
      publishedCycle = signature;
      const { label, station } = stages[active];
      parent.postMessage({ type: 'twin-cycle', stage: label, station, time, duration, warehouse: warehouseReadout }, location.origin);
    }
  }
  dirty = true;
}

function setRunning(value) {
  if (running !== value) lastFrame = undefined;
  running = value;
  renderTwinControls();
}

function jumpToStage(index) {
  const stage = stages[index];
  if (currentTwinMode() === 'demo') {
    const current = warehouse && stages !== auxiliaryStages ? warehouseCycle(demoRuntime, processDuration) : null;
    const start = current && stage.station === 'warehouse'
      ? current.start + (BATCH_SIZE - 1 - current.piece) * processDuration
      : current?.start ?? 0;
    demoRuntime = start + stage.start;
    seekDemoRuntime();
    setRunning(false);
  }
  selectStation(stage.station);
  if (following) followStage(index);
  else fit(currentObjects());
}

function updateCycleDuration(runtime) {
  const cycle = warehouseCycle(runtime, processDuration);
  const next = warehouse && stages !== auxiliaryStages ? cycle.duration : duration;
  if (next !== duration) {
    duration = next;
    $('timeline').max = duration;
    for (const tick of $('timelineTicks').children) tick.style.left = Number(tick.dataset.start) / duration * 100 + '%';
  }
  return cycle;
}

function seekDemoRuntime() {
  const isBatch = warehouse && stages !== auxiliaryStages;
  const phase = isBatch ? updateCycleDuration(demoRuntime).elapsed : Math.min(demoRuntime, duration);
  seek(phase, demoRuntime % auxiliaryDuration, demoRuntime);
}

function useAnimationRange(auxiliary) {
  stages = auxiliary ? auxiliaryStages : workpieceStages;
  duration = auxiliary ? auxiliaryDuration : processDuration;
  demoRuntime = 0;
  $('timeline').max = duration;
  $('step').disabled = stages.length < 2;
  stageIndex = -1;
  stageButtons = stages.map((stage, index) => {
    const wrapper = document.createElement('div');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = stage.label;
    button.title = '查看' + stage.label + '工位';
    button.onclick = () => jumpToStage(index);
    wrapper.append(button);
    return button;
  });
  $('processSteps').replaceChildren(...stageButtons.map(button => button.parentElement));
  const ticks = stages.slice(1).map(stage => {
    const tick = document.createElement('span');
    tick.dataset.start = stage.start;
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
  $('vision').onclick = focusVision;
  $('closeVision').onclick = () => {
    vision?.setOpen(false);
    $('vision').focus({ preventScroll: true });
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
  const showEquipmentInfo = show => {
    $('equipmentList').hidden = show;
    $('equipmentInfo').hidden = !show;
    $('showEquipmentList').setAttribute('aria-pressed', String(!show));
    $('showEquipmentInfo').setAttribute('aria-pressed', String(show));
    $('equipmentList').parentElement.scrollTop = 0;
  };
  $('showEquipmentList').onclick = () => showEquipmentInfo(false);
  $('showEquipmentInfo').onclick = () => showEquipmentInfo(true);
  $('focus').onclick = () => { cancelFollowing(); focusSelection(); };
  $('isolate').onclick = () => {
    if (!selection && selectedStation === 'all') return;
    visibility.isolated = !visibility.isolated;
    applyVisibility();
  };
  $('restoreVisibility').onclick = () => {
    visibility.isolated = false;
    applyVisibility();
  };
  const setInspectorCollapsed = collapsed => {
    $('inspectorBody').hidden = collapsed;
    $('inspectorActions').hidden = collapsed;
    $('togglePanel').textContent = collapsed ? '+' : '−';
    $('togglePanel').setAttribute('aria-expanded', String(!collapsed));
    $('togglePanel').setAttribute('aria-label', collapsed ? '展开设备面板' : '收起设备面板');
  };
  setInspectorCollapsed(matchMedia('(max-width: 700px)').matches);
  $('togglePanel').onclick = () => setInspectorCollapsed(!$('inspectorBody').hidden);
  $('animationRange').onchange = () => useAnimationRange($('animationRange').value === 'auxiliary');
  $('speed').onchange = () => { speed = Number($('speed').value); };
  $('timeline').oninput = () => {
    const start = warehouse && stages !== auxiliaryStages ? warehouseCycle(demoRuntime, processDuration).start : 0;
    demoRuntime = start + Number($('timeline').value);
    seekDemoRuntime();
    setRunning(false);
  };
  $('step').onclick = () => jumpToStage((stageIndex + 1) % stages.length);
  $('reset').onclick = () => { demoRuntime = 0; seekDemoRuntime(); setRunning(false); };
  $('play').onclick = () => {
    if (currentTwinMode() !== 'demo') {
      requestLineCommand();
      return;
    }
    if (!running && time >= duration && (!warehouse || stages === auxiliaryStages)) { demoRuntime = 0; seekDemoRuntime(); }
    setRunning(!running);
  };
  // 用户一旦自己拖动视角，就中断当前飞行，避免和手动操作抢相机。
  controls.addEventListener('start', () => { flight = undefined; trackingWarehouse = false; });

  const pointer = new T.Vector2();
  const ray = new T.Raycaster();
  ray.layers.enable(1);
  let down;
  renderer.domElement.onpointerdown = event => { down = [event.clientX, event.clientY]; };
  renderer.domElement.onpointerup = event => {
    if (!down || Math.hypot(event.clientX - down[0], event.clientY - down[1]) > 5) return;
    pointer.set(event.clientX / innerWidth * 2 - 1, 1 - event.clientY / innerHeight * 2);
    ray.setFromCamera(pointer, camera);
    const hit = ray.intersectObjects(pickable.filter(mesh => mesh.visible &&
      (warehouse?.robot.visible || modelByMesh.get(mesh) !== 'AMR_001') &&
      (warehouse?.storage.visible || modelByMesh.get(mesh) !== 'WAREHOUSE_001') &&
      (warehouse?.dock.visible || !['TRAY_LIFT_001', 'TRAY_OUT_001'].includes(modelByMesh.get(mesh))) &&
      (warehouse?.tray.visible || modelByMesh.get(mesh) !== 'TRAY_OUT_001')), false)[0];
    if (!hit) return;
    selection = hit.object;
    const code = modelByMesh.get(selection);
    selectedStation = code ?? selectable.get(selection) ?? 'all';
    applyVisibility();
    updateEquipmentDetails();
    updateDeviceLive();
  };
  renderer.domElement.ondblclick = () => { if (selection) fit([selection]); };
}

function updateExhaustFans(now) {
  if (!visibility.shell || visibility.isolated || now - lastFanFrame < FAN_FRAME_INTERVAL_MS) return;
  const fanTime = (demoMode ? time : liveSeconds) * 1000;
  const angle = (fanTime % FAN_TURN_MS) / FAN_TURN_MS * Math.PI * 2;
  if (angle === lastFanAngle && !dirty) return;
  lastFanAngle = angle;
  lastFanFrame = now;
  camera.updateMatrixWorld();
  fanFrustum.setFromProjectionMatrix(viewProjection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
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
  const delta = lastFrame === undefined ? 0 : Math.min((now - lastFrame) / 1000, .12);
  if (currentTwinMode() === 'demo') {
    if (running) {
      demoRuntime += delta * speed;
      if (!warehouse || stages === auxiliaryStages) demoRuntime %= duration;
      seekDemoRuntime();
    }
  } else {
    syncLineMotion(delta);
  }
  lastFrame = now;
  updateFlight(now);
  if (trackingWarehouse && warehouse) {
    const position = warehouse.robot.position;
    const target = new T.Vector3(position.x + .68, position.y + .80, position.z - .12);
    const offset = new T.Vector3(-3.55, 3.05, 4.85);
    controls.target.lerp(target, .1);
    camera.position.lerp(target.add(offset), .1);
    dirty = true;
  }
  controls.update();
  updateExhaustFans(now);
  if (dirty) {
    if (renderFX) renderFX.render(delta);
    else renderer.render(scene, camera);
    layoutTwinBadges();
    dirty = false;
  }
}

async function init() {
  renderer = new T.WebGLRenderer({ antialias: true, alpha: overviewPreview });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.25));
  renderer.setSize(innerWidth, innerHeight);
  renderer.toneMapping = T.ACESFilmicToneMapping;
  // The overview preview always uses the direct renderer.
  fxOptions = overviewPreview ? { composer: false, shadows: false, ao: false, bloom: false } : readRenderOptions();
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
  if (fxOptions.shadows) configureShadowLight(renderer, keyLight);
  applyTheme(currentTheme);

  const loader = new GLTFLoader();
  const response = await fetch(MODEL_RELEASE + 'manifest.json', { cache: 'no-cache' });
  if (!response.ok) throw new Error('找不到 v46 资源清单');
  const { modelHash } = await response.json();
  if (!/^[a-f0-9]{64}$/.test(modelHash)) throw new Error('v46 资源清单无效');
  const [asset, hallAsset, rearWallAsset, slogansAsset] = await Promise.all([
    loader.loadAsync(MODEL_RELEASE + 'factory.glb?v=' + modelHash, event => {
      if (event.total) {
        const percent = Math.min(100, Math.round(event.loaded / event.total * 100));
        $('loadText').textContent = percent < 100 ? '正在下载 v46 模型 ' + percent + '%' : '正在解析 v46 模型和动画';
        $('loadbar').style.width = percent + '%';
      }
    }),
    loader.loadAsync(HALL_MODEL),
    loader.loadAsync(REAR_WALL_MODEL),
    loader.loadAsync(HALL_SLOGANS).catch(error => { console.warn('安全标语模型未加载', error); return null; }),
  ]);
  const workpiece = asset.animations.find(clip => clip.name === WORKPIECE_CLIP);
  if (!workpiece) throw new Error('模型缺少工件全流程动画');
  processDuration = Math.round((workpiece.duration - FIRST_FRAME) * 24) / 24;

  installDeliveredRoof(T, asset.scene, hallAsset.scene);
  prepareProduction(asset, hallAsset);
  production = asset.scene;
  prepareHallVisibility(production);
  fitMachiningArm(asset);
  fitCncTableSupport(T, production);
  fitInspectionStation(T, production);
  hall = hallAsset.scene;
  if (slogansAsset) hall.add(slogansAsset.scene);   // wall slogans ride along with the hall root (scale + fit map)
  prepareSchemeBHall(T, hall);
  exhaustFans = prepareExhaustFans(T, hall, rearWallAsset.scene.getObjectByName('hall_back').geometry, { omitMiddleRearFan: true });
  fitReviewedProductionHall(T, hall);
  mountHallSafetySigns(T, hall, slogansAsset?.scene);
  prepareHallVisibility(hall);
  // Fan bounds are cached by prepareExhaustFans before the reviewed wall moves.
  for (const fan of exhaustFans) fan.bounds.center.copy(fan.rotors[0].part.getWorldPosition(new T.Vector3()));
  scene.add(hall, production);
  if (fxOptions.shadows) {
    markShadows(production, true, true);
    markShadows(hall, false, true);
  }
  batchConveyor(asset);
  registerMeshes(asset);

  initTwinBadges();
  vision = createVisionScan(T, { production, demo: demoMode });
  $('vision').disabled = !vision;

  const knownTargets = new Set();
  production.traverse(object => knownTargets.add(object.name));
  const bakedLogisticsTargets = new Set();
  for (const name of ['AMR_001', 'TRAY_OUT_001', 'TRAY_LIFT_001', 'WAREHOUSE_001']) {
    production.getObjectByName(name)?.traverse(node => bakedLogisticsTargets.add(node.name));
  }
  const productionClips = asset.animations.filter(clip => clip.tracks.every(track => {
    const nodeName = T.PropertyBinding.parseTrackName(track.name).nodeName;
    return knownTargets.has(nodeName) && !bakedLogisticsTargets.has(nodeName);
  }));
  restoreCncMotion(T, production, productionClips);
  fitChuckHandoff(T, productionClips);
  seatCncWorkpiece(T, production, productionClips);
  retimePickupStopper(productionClips);
  auxiliaryDuration = Math.round((Math.max(...productionClips.map(clip => clip.duration)) - FIRST_FRAME) * 24) / 24;
  const [mainClips, auxiliaryClips] = [[], []];
  for (const clip of productionClips) {
    (clip.duration - FIRST_FRAME > processDuration + .1 ? auxiliaryClips : mainClips).push(clip);
  }
  mainClock = createClock(production, mainClips);
  auxiliaryClock = createClock(production, auxiliaryClips);
  installWarehouse();
  if (fxOptions.shadows && warehouse?.group) markShadows(warehouse.group, true, true);
  if (monitorPreview) mountMonitorDeck();
  renderEquipmentList();
  $('animationRange').disabled = auxiliaryDuration <= processDuration;
  for (const id of ['play', 'reset', 'timeline', 'focus']) $(id).disabled = false;
  controlsEnabled = true;
  renderTwinModeUI();
  bindControls();
  useAnimationRange(false);
  const requestedDevice = new URLSearchParams(location.search).get('device');
  if (demoMode && requestedDevice === 'AMR_001' && warehouse) {
    demoRuntime = (BATCH_SIZE - 1) * processDuration + processDuration - 2;
    seekDemoRuntime();
    selectStation('AMR_001');
    focusSelection();
    trackingWarehouse = true;
    setRunning(true);
  } else if (demoMode && requestedDevice === 'TRAY_LIFT_001' && warehouse) {
    demoRuntime = BATCH_SIZE * processDuration + 8;
    seekDemoRuntime();
    selectStation(requestedDevice);
    focusSelection();
    setRunning(true);
  } else if (requestedDevice === 'VISION_001' && vision) focusVision();
  else if (deviceMeshes.has(requestedDevice)) {
    selectStation(requestedDevice);
    focusSelection();
  }
  $('loading').remove();
  const assetInfo = { type: 'continuous-twin-ready', version: 'v46', clips: productionClips.length, duration, auxiliaryDuration, warehouseCapacity: warehouse ? WAREHOUSE_CAPACITY : 0 };
  console.info('CELL_READY', JSON.stringify(assetInfo));
  parent.postMessage(assetInfo, location.origin);
  requestTwinState();
  if (fxOptions.composer) {
    renderFX = createRenderFX(renderer, scene, camera, {
      width: innerWidth,
      height: innerHeight,
      useAO: fxOptions.ao,
      useBloom: fxOptions.bloom,
    });
  }
  frameId = requestAnimationFrame(frame);

  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
    if (renderFX) renderFX.setSize(innerWidth, innerHeight);
    if (monitorPreview && selectedStation === 'all') home();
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
    for (const batch of conveyorBatches) batch.dispose();
    environmentTarget.dispose();
    renderFX?.dispose();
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
const standalone = window.self === window.top;
const twinParams = new URLSearchParams(location.search);
const demoMode = !overviewPreview && (twinParams.get('demo') === '1' || (standalone && twinParams.get('live') !== '1'));
let controlsEnabled = false;
let liveSeconds = 0;
let lastRunSeconds = null;
let commandSequence = 0;
let pendingLineCommand;

function currentTwinMode() {
  if (demoMode) return 'demo';
  return lineClock() ? 'live' : 'offline';
}

function lineClock() {
  return productionClock(twinState.snapshot);
}

function renderTwinModeUI() {
  const mode = currentTwinMode();
  const indicator = $('liveIndicator');
  const banner = $('liveBanner');
  indicator.dataset.mode = mode;
  $('liveModeText').textContent = mode === 'live' ? '实时数据' : mode === 'offline' ? '实时不可用' : '本地演示';
  banner.hidden = mode === 'live';
  banner.dataset.mode = mode;
  banner.textContent = mode === 'demo'
    ? '本地演示 · 可查看工序和设备模型'
    : '等待产线遥测 · 模型保持当前工序';
  renderTwinControls();
  renderWarehouseReadout();
}

function renderTwinControls(clock = demoMode ? null : lineClock()) {
  const control = $('play');
  const starting = pendingLineCommand?.command === 'START';
  const status = clock?.status ?? 'OFFLINE';
  const canStart = clock?.automatic && status === 'STOPPED';
  control.textContent = pendingLineCommand ? (starting ? '等待启动确认' : '等待停机确认')
    : demoMode ? (running ? '暂停演示' : '运行演示') : clock?.running ? '停止整线' : '启动整线';
  control.disabled = !controlsEnabled || Boolean(pendingLineCommand) ||
    (!demoMode && !clock?.running && !canStart);
  const state = $('systemState');
  state.dataset.state = (demoMode ? running : clock?.running) ? 'running' : status.toLowerCase();
  state.textContent = demoMode ? (running ? '演示运行中' : '演示已暂停')
    : clock ? (clock.running ? '生产运行中' : status === 'FAULT' ? '故障停机'
      : status === 'INTERLOCK' ? '联锁停机' : !clock.automatic ? '非自动模式' : '生产已停止')
    : '等待实时数据';
  $('timeline').disabled = !controlsEnabled || !demoMode;
  $('step').hidden = !demoMode;
  $('step').disabled = !controlsEnabled || stages.length < 2;
  $('reset').hidden = !demoMode;
  for (const item of document.querySelectorAll('.demo-control')) item.hidden = !demoMode;
}

function finishLineCommand(message) {
  clearTimeout(pendingLineCommand?.timeout);
  pendingLineCommand = undefined;
  $('lineCommandFeedback').textContent = message;
  renderTwinControls();
}

function requestLineCommand() {
  const clock = lineClock();
  if (!clock || pendingLineCommand || (!clock.running && !(clock.automatic && clock.status === 'STOPPED'))) return;
  const command = clock.running ? 'STOP' : 'START';
  const requestId = ++commandSequence;
  const timeout = setTimeout(() => finishLineCommand('未收到设备状态确认，请检查产线状态'), 10000);
  pendingLineCommand = { command, requestId, timeout };
  $('lineCommandFeedback').textContent = '等待设备状态确认';
  renderTwinControls(clock);
  parent.postMessage({ type: 'twin-line-command', command, requestId }, location.origin);
}

function syncLineMotion(delta) {
  const clock = lineClock();
  if (!clock || !duration) return;
  if (clock.seconds !== null) {
    // Reconcile to the simulator clock on both transitions and telemetry updates.
    liveSeconds = clock.seconds;
  } else if (clock.running) {
    // Allow existing equipment that provides only its run state to keep cycling.
    liveSeconds += delta;
  }
  const phase = warehouse ? updateCycleDuration(liveSeconds).elapsed : liveSeconds % processDuration;
  const auxiliaryPhase = auxiliaryDuration ? liveSeconds % auxiliaryDuration : phase;
  if (phase !== time || liveSeconds !== lastRunSeconds) {
    seek(phase, auxiliaryPhase, liveSeconds);
    lastRunSeconds = liveSeconds;
  }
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
  const clock = demoMode ? null : lineClock();
  if (pendingLineCommand && clock &&
      (pendingLineCommand.command === 'START' ? clock.running : clock.status === 'STOPPED')) {
    finishLineCommand(clock.running ? '整线已启动' : '整线已停止');
  }
  renderTwinModeUI();
  vision?.updateReading(visionReading());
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
  if (data.type === 'twin-line-command-result' && event.source === parent &&
      pendingLineCommand && data.requestId === pendingLineCommand.requestId && data.error) {
    finishLineCommand(data.error);
    return;
  }
  if (data.type !== 'twin-snapshot' || event.source !== parent || demoMode) return;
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
const badgeCamera = new T.Matrix4();
const badgeProjection = new T.Matrix4();
const badgePoint = new T.Vector3();
let badgeViewportWidth = 0;
let badgeViewportHeight = 0;

// 每个有实体模型的设备一块状态牌（三台机械臂共用一个遥测码，但各自独立显示）。
const TWIN_BADGE_SPECS = [
  { key: 'FEEDER_001', code: 'FEEDER_001', label: '托盘阵列上料机', match: /^GG-ASM_AF0_ASM/, anchor: 0.72 },
  { key: 'CONVEYOR_001', code: 'CONVEYOR_001', label: '滚筒输送线（16 段）', match: /^滚筒输送线_16段/, anchor: 0.38 },
  { key: 'MOTOR_001', code: 'MOTOR_001', label: '立式铣削中心', match: /^(?:21-000|GS-260MS_)/, anchor: 0.66 },
  { key: 'ROBOT_A', code: 'ROBOT_001', label: '六轴机械臂（A·上料）', match: /^六轴机械手装配体$/, anchor: 0.52, atBase: true },
  { key: 'ROBOT_C', code: 'ROBOT_001', label: '六轴机械臂（C·加工）', match: /^六轴机械手装配体003$/, anchor: 0.52, atBase: true },
  { key: 'ROBOT_B', code: 'ROBOT_001', label: '六轴机械臂（B·检测）', match: /^六轴机械手装配体001$/, anchor: 0.52, atBase: true },
  { key: 'VISION_001', code: 'VISION_001', label: '在线视觉复核单元', match: /^AQA-021/, anchor: 0.62 },
  { key: 'STOPPER_001', code: 'CONVEYOR_001', label: '气动挡停（近端）', match: /^GATE_STOPPER$/, anchor: 0.55 },
  { key: 'STOPPER_002', code: 'CONVEYOR_001', label: '气动挡停（视觉工位）', match: /^GATE_STOPPER_VIS$/, anchor: 0.55 },
];
let showTwinBadges = !overviewPreview;

function findBadgeRoots(spec) {
  const direct = [];
  const nested = [];
  production.traverse(object => {
    if (object.isMesh || !spec.match.test(object.name)) return;
    (object.parent === production ? direct : nested).push(object);
  });
  return direct.length ? direct : nested;
}

function initTwinBadges() {
  const layer = $('twinBadges');
  for (const spec of TWIN_BADGE_SPECS) {
    const [root] = findBadgeRoots(spec);
    if (!root) continue;
    const box = new T.Box3().setFromObject(root);
    if (box.isEmpty()) continue;
    // Capture the installation position before any tracks move the equipment.
    const anchor = spec.atBase ? root.getWorldPosition(new T.Vector3()) : box.getCenter(new T.Vector3());
    anchor.y = T.MathUtils.lerp(box.min.y, box.max.y, spec.anchor);
    const el = document.createElement('div');
    el.className = 'twin-badge';
    el.hidden = true;
    const dot = document.createElement('i');
    const name = document.createElement('b');
    name.textContent = spec.label;
    const stateText = document.createElement('small');
    el.append(dot, name, stateText);
    layer.append(el);
    twinBadges.set(spec.key, { el, anchor, spec, stateText });
  }
  updateTwinBadges();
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
  const states = deviceStates(twinState.snapshot);
  for (const entry of twinBadges.values()) {
    const state = states[entry.spec.code];
    entry.el.hidden = !state;
    if (!state) continue;
    entry.el.style.setProperty('--badge', state.color);
    const text = `${state.label} · ${entry.spec.code}`;
    if (entry.stateText.textContent !== text) entry.stateText.textContent = text;
  }
}

/** 屏幕投影 + 矩形避让：重叠的状态牌自动上下错开，不遮挡彼此。 */
function layoutTwinBadges() {
  if (!showTwinBadges) return;
  const width = innerWidth, height = innerHeight;
  if (width === badgeViewportWidth && height === badgeViewportHeight &&
      badgeCamera.equals(camera.matrixWorldInverse) && badgeProjection.equals(camera.projectionMatrix)) return;
  badgeViewportWidth = width;
  badgeViewportHeight = height;
  badgeCamera.copy(camera.matrixWorldInverse);
  badgeProjection.copy(camera.projectionMatrix);
  const style = getComputedStyle($('twinBadges'));
  const minX = parseFloat(style.getPropertyValue('--badge-width')) + 8;
  const minY = parseFloat(style.getPropertyValue('--badge-height')) + 6;
  const items = [];
  for (const entry of twinBadges.values()) {
    const { el, anchor } = entry;
    const projected = badgePoint.copy(anchor).project(camera);
    const x = (projected.x * .5 + .5) * width;
    const y = (-projected.y * .5 + .5) * height;
    const inView = projected.z >= -1 && projected.z <= 1 &&
      x >= -minX / 2 && x <= width + minX / 2 && y >= -minY / 2 && y <= height + minY / 2;
    el.style.visibility = inView ? '' : 'hidden';
    if (inView) items.push({ el, x, y });
  }
  for (let pass = 0; pass < 4; pass += 1) {
    for (let i = 0; i < items.length; i += 1) {
      for (let j = i + 1; j < items.length; j += 1) {
        const a = items[i], b = items[j];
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

setInterval(() => { renderTwinHud(); renderTwinModeUI(); vision?.updateReading(visionReading()); }, 1000);
function renderBadgeToggle() {
  toggleState('badges', showTwinBadges);
  $('badges').textContent = showTwinBadges ? '隐藏状态牌' : '显示状态牌';
  $('twinBadges').hidden = !showTwinBadges;
}

$('badges').addEventListener('click', () => {
  showTwinBadges = !showTwinBadges;
  renderBadgeToggle();
  dirty = true;
});
renderBadgeToggle();
renderTwinModeUI();
init().catch(showError);
