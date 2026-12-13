// World coordinates are in metres. CAD joint offsets are in millimetres.
export const BATCH_SIZE = 9;
export const TRANSFER_DURATION = 46;
export const RESERVE_CAPACITY = 5;

const FEED_START = 11;
const FEED_END = 14.5;
const LIFT_START = 15;
const LIFT_END = 17.5;
const RELOAD_START = 18;
const RELOAD_END = 22;

const STORED_AT = 33;
const RACK_X = [13.02, 14.39, 15.76, 17.13];
const RACK_ROWS = [{ z: -3.52, yaw: 0 }, { z: 3.20, yaw: Math.PI }];
const AISLE_Z = 2.39;
const PICK_Z = 1.48;
const TURN_X = 9.22;
const STANDOFF = 1.19;
const REACH = .338;
const COUPLER = .52;
const GRIP = .046;
const PITCH = .28;
const CELLS = [[-1,-1],[0,-1],[1,-1],[1,0],[1,1],[0,1],[-1,1],[-1,0],[0,0]];
const SLOT_HEIGHTS = [.53, .85, 1.17, 1.49];

const bays = RACK_ROWS.flatMap(row => RACK_X.map(x => ({ ...row, x })));
export const WAREHOUSE_CAPACITY = bays.length * SLOT_HEIGHTS.length;
const ease = x => x * x * (3 - 2 * x);

export function warehouseSlot(index) {
  const bay = bays[index % bays.length];
  return {
    ...bay,
    y: SLOT_HEIGHTS[Math.floor(index / bays.length)],
    approach: bay.z + Math.cos(bay.yaw) * STANDOFF,
  };
}

export function warehouseCycle(runtime, sourceDuration) {
  const duration = BATCH_SIZE * sourceDuration + TRANSFER_DURATION;
  const batch = Math.floor(runtime / duration);
  const within = runtime - batch * duration;
  const piece = Math.min(BATCH_SIZE - 1, Math.floor(within / sourceDuration));
  const elapsed = within - piece * sourceDuration;
  return {
    batch, piece, elapsed, start: batch * duration + piece * sourceDuration,
    duration: sourceDuration + (piece === BATCH_SIZE - 1 ? TRANSFER_DURATION : 0),
  };
}

export function warehouseState(runtime, sourceDuration) {
  const cycle = warehouseCycle(runtime, sourceDuration);
  const t = Math.max(0, cycle.elapsed - sourceDuration);
  const transferring = cycle.elapsed >= sourceDuration;
  const slot = cycle.batch % WAREHOUSE_CAPACITY;
  const received = cycle.batch + Number(t >= STORED_AT);
  return {
    ...cycle, transfer: t, slot, stored: slot + Number(t >= STORED_AT), received,
    dispatched: cycle.batch - slot,
    reserves: RESERVE_CAPACITY - Number(t > FEED_START && t < RELOAD_END),
    reservePhase: t <= FEED_START || t >= RELOAD_END ? '备盘就绪'
      : t < FEED_END ? '横移补盘' : t < LIFT_END ? '升降补位' : '底层补货',
    filling: t >= 5 ? 0 : cycle.piece + Number(cycle.elapsed >= sourceDuration - 1.0),
    phase: !transferring ? '托盘集料'
      : t < 8.7 ? '满盘接驳' : t < 17.5 ? '运往仓门'
      : t < 23 ? '通过仓门' : t < STORED_AT ? '整盘上架' : '空载返回',
  };
}

function addBlock(T, group, name, dimensions, center, material) {
  const mesh = new T.Mesh(new T.BoxGeometry(...dimensions), material);
  mesh.name = name;
  mesh.position.set(...center);
  group.add(mesh);
  return mesh;
}

export function openWarehouseRoom(T, hall) {
  const wall = hall.getObjectByName('hall_end_right');
  const office = hall.getObjectByName('office_block');
  if (!wall?.isMesh || !office?.geometry.index) return null;
  hall.updateMatrixWorld(true);
  const room = new T.Box3().setFromObject(office);
  const partition = new T.Box3().setFromObject(wall);
  const center = room.getCenter(new T.Vector3());
  const floorY = room.min.y;
  const doorZ = center.z;
  const doorWidth = 2.14;
  const doorHeight = 2.25;
  const half = doorWidth / 2;
  const walls = new T.Group();
  const panels = new T.Group();
  const panelGeometry = office.geometry.clone();
  const sections = { front: [], sides: [] };
  const point = new T.Vector3();
  for (let i = 0; i < panelGeometry.index.count; i += 3) {
    const tri = [0,1,2].map(offset => panelGeometry.index.getX(i + offset));
    const points = tri.map(index => point.fromBufferAttribute(panelGeometry.attributes.position, index).applyMatrix4(office.matrixWorld).clone());
    if (points.every(p => Math.abs(p.x - room.min.x) < 1e-4) ||
        points.every(p => Math.abs(p.y - floorY) < 1e-4)) continue;
    const side = points.every(p => Math.abs(p.z - room.max.z) < 1e-4) ? 'front' : 'sides';
    sections[side].push(...tri);
  }
  for (const [side, indices] of Object.entries(sections)) {
    if (!indices.length) continue;
    const mesh = office.clone(false);
    mesh.geometry = panelGeometry.clone();
    mesh.geometry.setIndex(indices);
    mesh.applyMatrix4(hall.matrixWorld);
    mesh.name = 'warehouse_' + side;
    (side === 'front' ? panels : walls).add(mesh);
  }
  panelGeometry.dispose();
  office.removeFromParent();
  wall.removeFromParent();

  const wallWidth = partition.max.x - partition.min.x;
  const wallHeight = partition.max.y - floorY;
  const wallX = partition.getCenter(new T.Vector3()).x;
  const wallMaterial = Array.isArray(wall.material) ? wall.material[0] : wall.material;
  for (const [lo, hi] of [[partition.min.z, doorZ - half], [doorZ + half, partition.max.z]]) {
    addBlock(T, walls, '仓门侧墙', [wallWidth, wallHeight, hi-lo], [wallX, floorY+wallHeight/2, (lo+hi)/2], wallMaterial);
  }
  addBlock(T, walls, '仓门过梁', [wallWidth, wallHeight-doorHeight, doorWidth], [wallX, floorY+(wallHeight+doorHeight)/2, doorZ], wallMaterial);
  const steel = new T.MeshStandardMaterial({color:'#1c4859', metalness:.55, roughness:.38});
  const yellow = new T.MeshStandardMaterial({color:'#e6aa36', roughness:.45});
  for (const side of [-1, 1]) {
    addBlock(T, walls, '仓门立柱', [.28,doorHeight,.07], [wallX,floorY+doorHeight/2,doorZ+side*(half+.035)], steel);
    addBlock(T, walls, '仓门防撞护角', [.31,.47,.085], [wallX,floorY+.235,doorZ+side*(half+.04)], yellow);
  }
  addBlock(T, walls, '仓门门框', [.28,.09,doorWidth+.14], [wallX,floorY+doorHeight+.045,doorZ], steel);
  const shutter = new T.Group();
  shutter.position.set(wallX, floorY+doorHeight, doorZ);
  const shutterMaterial = new T.MeshStandardMaterial({color:'#557887', metalness:.55, roughness:.4});
  for (let i=0; i<16; i++) {
    addBlock(T, shutter, '卷帘门板', [.07,.135,doorWidth-.04], [0,-(i+.5)*doorHeight/16,0], shutterMaterial);
  }
  walls.add(shutter);
  return { walls, panels, shutter, room, doorZ, floorY, wallX, doorWidth, doorHeight, originalWall: wall, originalRoom: office };
}

function warehouseLabel(T, message, width, height) {
  const sign = document.createElement('canvas');
  sign.width = 512;
  sign.height = 112;
  const ctx = sign.getContext('2d');
  ctx.fillStyle = '#13283c';
  ctx.fillRect(0, 0, 512, 112);
  ctx.strokeStyle = '#53beca';
  ctx.lineWidth = 5;
  ctx.strokeRect(2, 2, 508, 108);
  ctx.fillStyle = '#e7f8ff';
  ctx.font = 'bold 56px Microsoft YaHei, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(message, 256, 58);
  const texture = new T.CanvasTexture(sign);
  texture.colorSpace = T.SRGBColorSpace;
  return new T.Mesh(new T.PlaneGeometry(width,height), new T.MeshBasicMaterial({map:texture, side:T.DoubleSide}));
}

function createTrayMagazine(T, { original, bottom, datum, floorY, frame, gold }) {
  const magazine = new T.Group();
  magazine.name = 'TRAY_LIFT_001';
  magazine.position.set(datum.x + 1.27, floorY, datum.z);
  const deck = bottom - floorY;
  const pitch = .151;
  const loadingX = 1.06;
  const loadingHeight = deck - (RESERVE_CAPACITY - 1) * pitch;
  const steel = new T.MeshStandardMaterial({ color: '#a7bcc6', metalness: .62, roughness: .36 });
  const dark = new T.MeshStandardMaterial({ color: '#203a46', metalness: .43, roughness: .45 });
  const housing = new T.MeshStandardMaterial({ color: '#397b89', metalness: .45, roughness: .4 });
  const black = new T.MeshStandardMaterial({ color: '#26333b', roughness: .72 });
  function roller(group, name, radius, width, position, material) {
    const mesh = new T.Mesh(new T.CylinderGeometry(radius, radius, width, 16), material);
    mesh.name = name;
    mesh.rotation.x = Math.PI / 2;
    mesh.position.set(...position);
    group.add(mesh);
    return mesh;
  }

  for (const side of [-1, 1]) {
    for (const x of [-.39, .39]) {
      addBlock(T, magazine, '升降架立柱', [.055, deck+.06, .062], [x,(deck+.06)/2,side*.605], housing);
      addBlock(T, magazine, '地脚板', [.102,.012,.105], [x,.008,side*.605], dark);
      for (const offset of [-.033,.033]) {
        addBlock(T, magazine, '地脚螺栓', [.012,.008,.012], [x+offset,.018,side*.625], steel);
      }
    }
    addBlock(T, magazine, '链条护罩', [.096,deck-.12,.106], [0,(deck-.12)/2+.09,side*.628], housing);
    addBlock(T, magazine, '链条导轨', [.027,deck-.12,.012], [0,(deck-.12)/2+.09,side*.568], dark);
    addBlock(T, magazine, '升降架侧梁', [.84,.067,.05], [0,.079,side*.605], frame);
    addBlock(T, magazine, '升降架护栏', [.84,.048,.046], [0,deck+.039,side*.605], gold);
    roller(magazine, '链轮罩', .053, .041, [0,deck-.047,side*.655], dark);
    roller(magazine, '链轮轴端', .017, .049, [0,deck-.047,side*.655], steel);
    addBlock(T, magazine, '托盘到位传感器', [.055,.031,.035], [-.36,deck+.015,side*.644], dark);
    addBlock(T, magazine, '传感器反光面', [.035,.014,.003], [-.36,deck+.018,side*.624], gold);
  }
  addBlock(T, magazine, '升降驱动座', [.36,.10,.38], [0,.056,0], frame);
  roller(magazine, '升降电机', .065, .25, [0,.124,0], housing);
  roller(magazine, '升降减速箱', .054, .106, [0,.124,.17], dark);

  // The side-loading housing covers the incoming tray until it enters the lift.
  const cabinetWidth = 1.06;
  const cabinetTop = loadingHeight + .115;
  addBlock(T, magazine, '补盘舱底座', [cabinetWidth,.10,1.14], [loadingX,.05,.045], dark);
  addBlock(T, magazine, '底层补盘舱顶盖', [cabinetWidth,.029,1.17], [loadingX,cabinetTop,.045], housing);
  addBlock(T, magazine, '底层补盘舱底座', [cabinetWidth,.08,1.17], [loadingX,loadingHeight-.05,.045], frame);
  addBlock(T, magazine, '底层补盘舱端盖', [.033,cabinetTop,1.17], [loadingX+cabinetWidth/2,cabinetTop/2,.045], dark);
  for (const z of [-.53,.62]) {
    addBlock(T, magazine, '底层补盘舱侧护板', [cabinetWidth,cabinetTop-.06,.027], [loadingX,(cabinetTop+.06)/2,z], housing);
    addBlock(T, magazine, '补货位标识条', [.64,.042,.007], [loadingX,cabinetTop-.074,z+Math.sign(z)*.016], gold);
  }
  for (const side of [-1,1]) {
    addBlock(T, magazine, '底层进盘轨道', [1.49,.022,.05], [.92,loadingHeight-.011,side*.29], steel);
  }

  const transferTrack = new T.Group();
  const transferRollers = [];
  transferTrack.position.set(datum.x, floorY, datum.z);
  for (const side of [-1,1]) {
    const railZ = side*.24;
    addBlock(T, transferTrack, '横移导轨', [1.56,.024,.095], [.025,deck-.012,railZ], frame);
    for (const x of [-.37,-.11,.15,.41,.67]) {
      transferRollers.push(roller(transferTrack, '横移滚轮', .027, .075, [x,deck-.027,railZ], steel));
    }
    for (const x of [-.31,.61]) {
      addBlock(T, transferTrack, '横移支架', [.052,deck-.024,.052], [x,(deck-.024)/2,railZ], frame);
      addBlock(T, transferTrack, '横移支架地脚', [.095,.012,.095], [x,.006,railZ], dark);
    }
  }

  const staged = Array.from({ length: RESERVE_CAPACITY + 1 }, (_, index) => {
    const pallet = original.clone(true);
    pallet.name = index === RESERVE_CAPACITY ? '底层补货托盘' : '备盘 ' + (index + 1);
    magazine.add(pallet);
    return pallet;
  });
  const carriers = staged.map((_, index) => {
    const carrier = new T.Group();
    carrier.name = '升降托架 ' + (index + 1);
    const arms = [-1, 1].map(side =>
      addBlock(T, carrier, '链条托盘承托臂', [.70,.022,.123], [0,-.011,side*.397], steel));
    magazine.add(carrier);
    return { carrier, arms };
  });

  function update(t) {
    const progress = (start, end) => ease(T.MathUtils.clamp((t - start) / (end - start), 0, 1));
    const feed = progress(FEED_START, FEED_END);
    const lift = progress(LIFT_START, LIFT_END);
    const reload = progress(RELOAD_START, RELOAD_END);
    const travel = (magazine.position.x - datum.x) * feed;
    staged[0].position.set(-travel, deck, 0);
    for (const wheel of transferRollers) wheel.rotation.y = travel / .027;
    for (let index=1; index<RESERVE_CAPACITY; index++) {
      staged[index].position.y = deck - pitch*(index-lift);
    }
    staged[RESERVE_CAPACITY].position.set(loadingX*(1-reload), loadingHeight, 0);
    for (const [index, { carrier, arms }] of carriers.entries()) {
      const returning = index === 0;
      const entering = index === RESERVE_CAPACITY;
      const extension = returning ? 1-progress(FEED_END,LIFT_START)
        : entering ? progress(LIFT_END,RELOAD_START) : 1;
      carrier.visible = extension > 0;
      carrier.position.y = entering ? loadingHeight : staged[index].position.y;
      arms[0].position.z = -.397-.23*(1-extension);
      arms[1].position.z = .397+.23*(1-extension);
    }
  }
  return { magazine, transferTrack, update };
}

export function createWarehouse(T, { robotAsset, rackAsset, part, trayPieces, layout }) {
  const { floorY, doorZ } = layout;
  const group = new T.Group();
  const robot = new T.Group();
  const storage = new T.Group();
  const dock = new T.Group();
  robot.name = 'AMR_001';
  storage.name = 'WAREHOUSE_001';
  group.add(robot, storage, dock, layout.walls, layout.panels);
  const sign = warehouseLabel(T, '成品仓库', 1.72, .376);
  sign.rotation.y = -Math.PI/2;
  sign.position.set(layout.wallX-.151,floorY+2.55,doorZ);
  layout.walls.add(sign);
  robotAsset.scale.setScalar(.001);
  robot.add(robotAsset);
  rackAsset.scale.setScalar(.001);
  const racks = [];
  const shelfLabels = new T.Group();
  storage.add(shelfLabels);
  for (const [i,bay] of bays.entries()) {
    const rack = rackAsset.clone(true);
    rack.position.set(bay.x, floorY, bay.z);
    rack.rotation.y = bay.yaw;
    const code = (i < RACK_X.length ? 'A' : 'B') + String(i % RACK_X.length + 1).padStart(2,'0');
    const label = warehouseLabel(T, code, .54, .09);
    label.position.set(bay.x,floorY+1.94,bay.z+Math.cos(bay.yaw)*.534);
    label.rotation.y = bay.yaw;
    shelfLabels.add(label);
    storage.add(rack);
    racks.push(rack);
  }
  const lift = robotAsset.getObjectByName('Lift_carriage');
  const extension = robotAsset.getObjectByName('Extension');
  const left = robotAsset.getObjectByName('Jaw_Left');
  const right = robotAsset.getObjectByName('Jaw_Right');
  const wheels = [1, 2].map(i => robotAsset.getObjectByName('Wheel_' + i));
  const datum = new T.Vector3();
  const rotation = new T.Quaternion();
  const worldScale = new T.Vector3();
  const tray = new T.Group();
  tray.name = 'Indexed_outfeed_tray';
  dock.add(tray);
  const inventory = [];
  const original = new T.Group();
  const frame = new T.MeshStandardMaterial({color:'#4e6570',metalness:.65,roughness:.36});
  const gold = new T.MeshStandardMaterial({color:'#d9a04b',metalness:.69,roughness:.35});

  function initializeHandoff() {
    part.getWorldPosition(datum);
    part.getWorldQuaternion(rotation);
    part.getWorldScale(worldScale);
    const bottom = new T.Box3().setFromObject(trayPieces[0]).min.y;
    for (const source of trayPieces) {
      const component = source.clone(true);
      source.updateWorldMatrix(true, false);
      component.applyMatrix4(source.matrixWorld.clone().multiply(source.matrix.clone().invert()));
      component.position.sub(new T.Vector3(datum.x,bottom,datum.z));
      original.add(component);
      source.removeFromParent();
    }
    addBlock(T, original, '托盘对接耳', [.176,.04,.15], [0,.036,COUPLER-.035], gold);
    tray.add(original.clone(true));
    for (let i=0; i<WAREHOUSE_CAPACITY; i++) {
      const slot = warehouseSlot(i);
      const pallet = original.clone(true);
      pallet.position.set(slot.x, floorY+slot.y, slot.z);
      pallet.rotation.y = slot.yaw;
      const parts = CELLS.map(() => copyWorkpiece());
      parts.forEach((item, index) => setPocket(item,index,bottom));
      pallet.add(...parts);
      storage.add(pallet);
      inventory.push(pallet);
    }
    const parts = CELLS.map(() => copyWorkpiece());
    parts.forEach((item, index) => setPocket(item,index,bottom));
    tray.add(...parts);
    return { bottom, parts };
  }

  function copyWorkpiece() {
    const item = part.clone(true);
    item.quaternion.copy(rotation);
    item.scale.copy(worldScale);
    return item;
  }

  function setPocket(item, index, bottom) {
    const [x,z] = CELLS[index];
    item.position.set(x*PITCH, datum.y-bottom,z*PITCH);
  }

  const { bottom, parts } = initializeHandoff();
  const supply = createTrayMagazine(T, { original, bottom, datum, floorY, frame, gold });
  dock.add(supply.magazine, supply.transferTrack);
  const parkedLift = .82;
  const pickHeight = bottom - floorY + GRIP;
  const pickExtension = PICK_Z-datum.z-COUPLER-REACH;
  const placeExtension = STANDOFF-COUPLER-REACH;
  const entrance = new T.Group();
  storage.add(entrance);
  const marker = new T.MeshBasicMaterial({ color:'#24abd1', transparent:true, opacity:.78 });
  const dash = new T.PlaneGeometry(.17,.043);
  const route = [[datum.x,AISLE_Z],[TURN_X,AISLE_Z],[TURN_X,doorZ],[17.85,doorZ]];
  for (let i=1; i<route.length; i++) {
    const [ax,az]=route[i-1], [bx,bz]=route[i];
    const heading=Math.atan2(bz-az,bx-ax);
    const length=Math.hypot(bx-ax,bz-az);
    for(let offset=.13; offset<length; offset+=.25){
      const line=new T.Mesh(dash,marker);
      line.rotation.set(-Math.PI/2,0,-heading);
      line.position.set(ax+(bx-ax)*offset/length,floorY+.007,az+(bz-az)*offset/length);
      entrance.add(line);
    }
  }

  const aisleMark = new T.MeshBasicMaterial({color:'#d29b29'});
  const rackZone = new T.MeshBasicMaterial({color:'#3c5868',transparent:true,opacity:.22,depthWrite:false});
  function floorStrip(name, x, z, length, width, material) {
    const mark = new T.Mesh(new T.PlaneGeometry(length,width),material);
    mark.name = name;
    mark.rotation.x = -Math.PI/2;
    mark.position.set(x,floorY+.004,z);
    entrance.add(mark);
  }
  for (const row of RACK_ROWS) {
    const direction = Math.cos(row.yaw);
    floorStrip('货架区地坪',15.075,row.z,5.58,1.35,rackZone);
    floorStrip('托盘停靠区边线',15.075,row.z+direction*1.82,5.58,.045,aisleMark);
    for (const x of RACK_X) {
      floorStrip('货位对准线',x,row.z+direction*1.36,.065,.82,marker);
    }
  }

  let partInProcess = true;
  let partInView = true;
  function setPartVisibility(visible) {
    partInView = visible;
    part.visible = partInView && partInProcess;
  }

  function update(runtime, sourceDuration) {
    const state = warehouseState(runtime, sourceDuration);
    const { piece, elapsed, transfer:t } = state;
    const target = warehouseSlot(state.slot);
    const liftAtSlot = target.y+GRIP;
    const east = -Math.PI/2;
    const dockYaw = target.yaw === 0 ? 0 : -Math.PI;
    let odometer = 0;
    const keys = [
      [0,datum.x,AISLE_Z,0,parkedLift,0,0],
      [2,datum.x,PICK_Z,0,pickHeight,0,0],
      [4,datum.x,PICK_Z,0,pickHeight,pickExtension,0],
      [5,datum.x,PICK_Z,0,pickHeight,pickExtension,1],
      [6.5,datum.x,PICK_Z,0,pickHeight+.19,pickExtension,1],
      [8,datum.x,PICK_Z,0,pickHeight+.19,0,1],
      [8.7,datum.x,AISLE_Z,0,.93,0,1],
      [10,datum.x,AISLE_Z,east,.93,0,1],
      [14,TURN_X,AISLE_Z,east,.93,0,1],
      [15,TURN_X,AISLE_Z,0,.93,0,1],
      [17.5,TURN_X,doorZ,0,.93,0,1],
      [18.5,TURN_X,doorZ,east,.93,0,1],
      [23,target.x,doorZ,east,.93,0,1],
      [24,target.x,doorZ,dockYaw,.93,0,1],
      [27,target.x,target.approach,dockYaw,liftAtSlot+.06,0,1],
      [30,target.x,target.approach,dockYaw,liftAtSlot+.06,placeExtension,1],
      [32,target.x,target.approach,dockYaw,liftAtSlot,placeExtension,1],
      [STORED_AT,target.x,target.approach,dockYaw,liftAtSlot,placeExtension,0],
      [34.5,target.x,target.approach,dockYaw,liftAtSlot,0,0],
      [36,target.x,doorZ,dockYaw,parkedLift,0,0],
      [37,target.x,doorZ,east,parkedLift,0,0],
      [40,TURN_X,doorZ,east,parkedLift,0,0],
      [41,TURN_X,doorZ,0,parkedLift,0,0],
      [42.5,TURN_X,AISLE_Z,0,parkedLift,0,0],
      [43.5,TURN_X,AISLE_Z,east,parkedLift,0,0],
      [45,datum.x,AISLE_Z,east,parkedLift,0,0],
      [TRANSFER_DURATION,datum.x,AISLE_Z,0,parkedLift,0,0],
    ];
    for (let i=0; i<keys.length; i++) {
      if (i) odometer+=Math.hypot(keys[i][1]-keys[i-1][1],keys[i][2]-keys[i-1][2]);
      keys[i].push(odometer);
    }
    const next = keys.findIndex(key=>key[0]>t);
    const end = next<0 ? keys.length-1 : next;
    const a=keys[end-1], b=keys[end];
    const fraction=ease(T.MathUtils.clamp((t-a[0])/(b[0]-a[0]),0,1));
    const [x,z,yaw,height,travel,closed,distance]=a.slice(1).map((value,index)=>T.MathUtils.lerp(value,b[index+1],fraction));
    robot.position.set(x,floorY,z);
    robot.rotation.y=yaw;
    lift.position.z=height*1000;
    extension.position.y=travel*1000;
    left.position.x=-123+27*closed;
    right.position.x=123-27*closed;
    wheels.forEach(wheel=>{wheel.rotation.x=distance/.098;});

    const inFlight=t>=5 && t<STORED_AT;
    const waitingForEmpty=t>=STORED_AT;
    const [cx,cz]=CELLS[piece];
    const [px,pz]=CELLS[(piece+BATCH_SIZE-1)%BATCH_SIZE];
    const slide = ease(T.MathUtils.clamp(elapsed / 2.1, 0, 1));
    tray.position.set(datum.x-T.MathUtils.lerp(px,cx,slide)*PITCH,bottom,datum.z-T.MathUtils.lerp(pz,cz,slide)*PITCH);
    tray.rotation.y=0;
    if(inFlight){
      const reach=REACH+travel+COUPLER;
      tray.position.set(x-Math.sin(yaw)*reach,floorY+height-GRIP,z-Math.cos(yaw)*reach);
      tray.rotation.y=yaw;
    }
    tray.visible=!waitingForEmpty;
    parts.forEach((item,i)=>{item.visible=i<piece || (t>0 && i===piece);});
    supply.update(t);
    inventory.forEach((pallet,i)=>{pallet.visible=i<state.stored;});
    partInProcess=t===0;
    setPartVisibility(partInView);

    const doorOpen=Math.min(T.MathUtils.clamp((t-15)/2.5,0,1),T.MathUtils.clamp((42-t)/2,0,1));
    layout.shutter.scale.y=1-.984*doorOpen;
    return state;
  }

  return { group, robot, storage, racks, dock, magazine: supply.magazine, transferTrack: supply.transferTrack, layout, setPartVisibility, update };
}
