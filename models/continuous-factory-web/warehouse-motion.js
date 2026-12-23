// World coordinates are in metres. CAD joint offsets are in millimetres.
export const BATCH_SIZE = 9;
export const WORKPIECE_CYCLE_SECONDS = 79.125;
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
export const OUTFEED_CELL_ORDER = CELLS;
export const WAREHOUSE_BAYS_PER_ROW = RACK_X.length;
export const WAREHOUSE_LEVEL_COUNT = SLOT_HEIGHTS.length;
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

export function warehouseState(runtime, sourceDuration = WORKPIECE_CYCLE_SECONDS) {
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

function prepareTrayMagazine(T, magazine, datum) {
  const deck = magazine.userData.deckHeight;
  const pitch = magazine.userData.pitch;
  const loadingX = magazine.userData.loadingX;
  const loadingHeight = deck - (RESERVE_CAPACITY - 1) * pitch;
  const transferTrack = magazine.getObjectByName('TRAY_LIFT_001_横移台');
  const rollerAxis = new T.Vector3(0, 0, 1);
  const wheelRotation = new T.Quaternion();
  const transferRollers = transferTrack.children
    .filter(node => node.name.startsWith('横移滚轮_'))
    .map(wheel => [wheel, wheel.quaternion.clone()]);
  const staged = Array.from({ length: RESERVE_CAPACITY }, (_, index) =>
    magazine.getObjectByName('TRAY_LIFT_001_备盘' + (index + 1)));
  staged.push(magazine.getObjectByName('TRAY_LIFT_001_底层补货托盘'));
  const carriers = staged.map((_, index) => {
    const carrier = magazine.getObjectByName('TRAY_LIFT_001_升降托架' + (index + 1));
    return { carrier, arms: carrier.children };
  });

  function update(t) {
    const progress = (start, end) => ease(T.MathUtils.clamp((t - start) / (end - start), 0, 1));
    const feed = progress(FEED_START, FEED_END);
    const lift = progress(LIFT_START, LIFT_END);
    const reload = progress(RELOAD_START, RELOAD_END);
    const travel = (magazine.position.x - datum.x) * feed;
    staged[0].position.set(-travel, deck, 0);
    for (const [wheel, rest] of transferRollers) {
      wheel.quaternion.copy(rest).multiply(wheelRotation.setFromAxisAngle(rollerAxis, travel / .027));
    }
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

export function createWarehouse(T, { robotAsset, racks: rackModel, magazine, part, trayPieces, outfeedRim, layout }) {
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
  robot.add(robotAsset);
  storage.add(rackModel);
  const racks = [rackModel];
  const lift = robotAsset.getObjectByName('Lift_carriage');
  const extension = robotAsset.getObjectByName('Extension');
  const left = robotAsset.getObjectByName('Jaw_Left');
  const right = robotAsset.getObjectByName('Jaw_Right');
  const wheels = [1, 2].map(i => robotAsset.getObjectByName('Wheel_' + i));
  const datum = new T.Vector3();
  const rotation = new T.Quaternion();
  const worldScale = new T.Vector3();
  const tray = new T.Group();
  tray.name = 'TRAY_OUT_001';
  dock.add(tray);
  const inventory = [];
  const original = new T.Group();
  const gold = new T.MeshStandardMaterial({color:'#d9a04b',metalness:.69,roughness:.35});

  function initializeHandoff() {
    part.getWorldPosition(datum);
    part.getWorldQuaternion(rotation);
    part.getWorldScale(worldScale);
    trayPieces[0].updateWorldMatrix(true, true);
    const bottom = new T.Box3().setFromObject(trayPieces[0]).min.y;
    for (const source of trayPieces) {
      const component = source.clone(true);
      source.updateWorldMatrix(true, false);
      component.applyMatrix4(source.parent.matrixWorld);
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
  const supply = prepareTrayMagazine(T, magazine, datum);
  const crossSlide = new T.Group();
  crossSlide.name = '出料托盘横向滑台';
  dock.add(crossSlide);
  const carriage = new T.Group();
  carriage.name = '出料托盘定位台';
  dock.add(carriage);
  const support = new T.Box3();
  for (const rim of outfeedRim.filter(part => /^STAND_Rim/.test(part.name))) support.expandByObject(rim, true);
  if (!support.isEmpty()) {
    const material = outfeedRim.find(part => /^STAND_Rim/.test(part.name)).material;
    const steel = Array.isArray(material) ? material[0] : material;
    const center = support.getCenter(new T.Vector3());
    center.y = support.max.y;
    carriage.position.copy(center);
    carriage.updateWorldMatrix(true, false);
    for (const rim of outfeedRim) carriage.attach(rim);
    const size = support.getSize(new T.Vector3());
    // The pallet indexes by one pocket in X or Z. The slide carries the
    // original rim over the stationary guides at every loading position.
    carriage.position.y = bottom - .001;
    const slideSteel = new T.MeshStandardMaterial({ color: '#535e62', metalness: .55, roughness: .48 });
    for (const z of [-.22, .22]) {
      addBlock(T, dock, '出料托架横向导轨', [size.x + 2 * PITCH, .026, .042],
        [center.x, bottom - .105, center.z + z], slideSteel);
      addBlock(T, crossSlide, '横向滑块', [.44, .026, .07],
        [0, bottom - .079, center.z + z], steel);
    }
    for (const x of [-.18, .18]) {
      addBlock(T, crossSlide, '出料托架纵向导轨', [.041, .034, .52 + 2 * PITCH],
        [x, bottom - .052, center.z], slideSteel);
      addBlock(T, carriage, '纵向滑块', [.067, .022, .51], [x, -.026, 0], steel);
    }
  }
  magazine.position.y = floorY;
  dock.add(magazine);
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
    const xOffset = T.MathUtils.lerp(px, cx, slide) * PITCH;
    const zOffset = T.MathUtils.lerp(pz, cz, slide) * PITCH;
    tray.position.set(datum.x - xOffset, bottom, datum.z - zOffset);
    crossSlide.position.x = tray.position.x;
    carriage.position.x = tray.position.x;
    carriage.position.z = tray.position.z;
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

  return { group, robot, storage, racks, dock, tray, magazine: supply.magazine, transferTrack: supply.transferTrack, layout, setPartVisibility, update };
}
