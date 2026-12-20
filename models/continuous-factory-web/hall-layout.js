/**
 * hall-layout.js
 *
 * 方案 B 厂房（42m×12m，右侧带 10m 办公区）替换原厂房后的布局标定。
 *
 * 原 cell.js 在加载 factory-hall-active.glb 后会调用本函数，让厂房在
 * 设备选择与相机包围盒注册之前完成缩放/平移。
 *
 * 生产主线（含 16 工位料仓、七工位装配、输送线）大致位于 x=-8.6~8m、
 * z=-3.3~3.7m。B 厂房主车间长 32m、宽 12m，右侧 10m 为办公区，
 * 因此不能按整栋中心对齐，而要按“主车间中心”对齐生产主线：
 *   - 长度方向缩放 0.68，宽度/高度缩放 0.70，主车间约 21.8m×8.4m；
 *   - 主车间中心（模型局部 x=-5m）平移到场景 x=0；
 *   - 整体 z 方向 +0.15m，让主车间中心贴近主线中心；
 *   - 办公区留在主线右侧，不压设备。
 */

const HALL_SCALE_X = 0.68;
const HALL_SCALE_Y = 0.70;
const HALL_SCALE_Z = 0.70;
const HALL_OFFSET_Z = 0.15;
const WORKSHOP_CENTER_LOCAL_X = -5;
const HALL_OFFSET_X = -WORKSHOP_CENTER_LOCAL_X * HALL_SCALE_X;
const ROOF_DETAILS = /^(?:gable_left|gable_right|fascia(?:[._]?001)?|office_roof|office_parapet)$/;
const EXHAUST_PART = /^(?:RF3|EM5)_Fan_02_/;
const EXHAUST_ROTOR = /^RF3_Fan_(\d{2})_(?:Blade_[1-4]|旋转轮盘|浅金饰环|轮盘螺钉_\d+|锥形轴盖)$/;

const MAIN_ROOF_PART = /^(?:hall_roof|fascia|ridge_cap|roof_monitor|monitor_cap|roof_seam|S43_(?:gutter_(?:front|rear)|monitor_curbs|roof_ribs_(?:front|rear)))$/;
const OFFICE_ROOF_PART = /^(?:office_roof|office_parapet|S12_roof_rib_[1-4])$/;
const modelName = object => (object.userData.name ?? object.name).replace(/\.\d{3}$/, '');

export function installDeliveredRoof(T, production, hall) {
  const sourceMain = production.getObjectByName('hall_roof');
  const sourceOffice = production.getObjectByName('office_roof');
  const targetMain = hall.getObjectByName('hall_roof');
  const targetOffice = hall.getObjectByName('office_roof');
  const sourceWall = production.getObjectByName('hall_front');
  const targetWall = hall.getObjectByName('hall_front');
  if (!sourceMain || !sourceOffice || !targetMain || !targetOffice ||
      !sourceWall || !targetWall || !production.getObjectByName('S43_roof_ribs_front')) return;

  // The delivery shares the hall's native footprint, but its floor was lowered
  // to the equipment datum. Match the eaves before applying the hall's web fit.
  const bounds = object => new T.Box3().setFromObject(object, true);
  const offsetY = bounds(targetWall).max.y - bounds(sourceWall).max.y;
  const replaceRoof = (parts, source, target) => {
    const sourceBox = bounds(source);
    const targetBox = bounds(target);
    const group = new T.Group();
    group.userData.Hall_Layer = 'roof';
    group.scale.x = (targetBox.max.x - targetBox.min.x) / (sourceBox.max.x - sourceBox.min.x);
    group.position.set(targetBox.min.x - sourceBox.min.x * group.scale.x, offsetY, 0);
    for (const object of [...hall.children]) {
      if (parts.test(modelName(object))) object.removeFromParent();
    }
    for (const object of [...production.children]) {
      if (parts.test(modelName(object))) group.add(object);
    }
    hall.add(group);
  };
  // Use the web hall's roof spans to keep the main roof and warehouse cap
  // fitted to the same partition instead of overlapping at the joint.
  replaceRoof(MAIN_ROOF_PART, sourceMain, targetMain);
  replaceRoof(OFFICE_ROOF_PART, sourceOffice, targetOffice);
}

export function prepareExhaustFans(T, hallRoot, rearWallGeometry, { omitMiddleRearFan = false } = {}) {
  const wall = hallRoot.getObjectByName('hall_back');
  wall.geometry.dispose();
  wall.geometry = rearWallGeometry;

  // The rear windows are 8 m apart. Copy the fan at x=-14 to the gap at x=2.
  for (const part of hallRoot.children.filter(child => EXHAUST_PART.test(child.name))) {
    const copy = part.clone();
    copy.name = part.name.replace('_Fan_02_', '_Fan_04_');
    copy.position.x += 16;
    hallRoot.add(copy);
  }

  if (omitMiddleRearFan) {
    const face = hallRoot.getObjectByName('RF3_Fan_03_方形面板');
    if (face) {
      // Take the hole centre from the wall-facing panel while both meshes
      // still share the authored hall coordinates.
      hallRoot.updateMatrixWorld(true);
      const center = wall.worldToLocal(new T.Box3().setFromObject(face, true).getCenter(new T.Vector3()));
      const material = wall.material;
      const circularPatch = new T.Shape();
      circularPatch.absarc(center.x, center.y, .432, 0, Math.PI * 2, false);
      const plug = new T.Mesh(new T.ExtrudeGeometry(circularPatch, {
        depth: .298, bevelEnabled: false, curveSegments: 64,
      }), material);
      plug.name = 'Sealed middle exhaust opening';
      plug.position.copy(wall.position);
      plug.position.z -= .149;
      plug.userData.Hall_Layer = 'envelope';
      hallRoot.add(plug);
      for (const part of [...hallRoot.children]) {
        if (/^(?:RF3|EM5)_Fan_03_/.test(part.name)) part.removeFromParent();
      }
    }
  }

  const fans = new Map();
  hallRoot.updateMatrixWorld(true);
  hallRoot.traverse(part => {
    const id = part.name.match(EXHAUST_ROTOR)?.[1];
    if (!id) return;
    if (!fans.has(id)) {
      fans.set(id, {
        bounds: new T.Sphere(part.getWorldPosition(new T.Vector3()), .5),
        rotors: [],
      });
    }
    fans.get(id).rotors.push({ part, initialRotation: part.quaternion.clone() });
  });
  return [...fans.values()];
}

/**
 * @param {object} T three.js 命名空间（由 cell.js 传入）
 * @param {object} hallRoot 厂房资产根节点（Object3D）
 */
export function fitProductionHall(T, hallRoot) {
  if (!hallRoot || typeof hallRoot.scale !== 'object') return;

  hallRoot.scale.set(HALL_SCALE_X, HALL_SCALE_Y, HALL_SCALE_Z);
  hallRoot.position.set(HALL_OFFSET_X, 0, HALL_OFFSET_Z);
  hallRoot.rotation.set(0, 0, 0);
  hallRoot.updateMatrixWorld(true);

  if (typeof console !== 'undefined' && console.debug) {
    console.debug('[hall-layout] 方案B厂房长度×0.68/宽高×0.70，主车间中心对齐生产主线');
  }
}

function separateOfficeCeiling(T, hallRoot) {
  const office = hallRoot.getObjectByName('office_block');
  const geometry = office?.geometry;
  if (!geometry?.index) return;

  geometry.computeBoundingBox();
  const topY = geometry.boundingBox.max.y;
  const positions = geometry.getAttribute('position');
  const walls = [];
  const ceiling = [];
  for (let i = 0; i < geometry.index.count; i += 3) {
    const triangle = [geometry.index.getX(i), geometry.index.getX(i + 1), geometry.index.getX(i + 2)];
    const isCeiling = triangle.every(index => Math.abs(positions.getY(index) - topY) < 1e-5);
    (isCeiling ? ceiling : walls).push(...triangle);
  }
  if (!ceiling.length || !walls.length) return;

  // The office shell was exported as a closed box, with a second roof face.
  const ceilingMesh = office.clone(false);
  ceilingMesh.name = 'office_ceiling';
  ceilingMesh.userData.Hall_Layer = 'roof';
  ceilingMesh.geometry = geometry.clone();
  ceilingMesh.geometry.setIndex(ceiling);
  ceilingMesh.geometry.boundingBox.min.y = topY;
  ceilingMesh.geometry.boundingSphere = ceilingMesh.geometry.boundingBox.getBoundingSphere(new T.Sphere());
  office.geometry = geometry.clone();
  office.geometry.setIndex(walls);
  office.parent.add(ceilingMesh);
}

export function prepareSchemeBHall(T, hallRoot, { keepNativeScale = false } = {}) {
  hallRoot.updateMatrixWorld(true);
  const bounds = new T.Box3();
  const center = new T.Vector3();
  // The original floor and solid foundation sit above the equipment datum.
  // Put the slab's walking surface at y=0 and the plinth underneath it.
  const floor = hallRoot.getObjectByName('floor_slab');
  const plinth = hallRoot.getObjectByName('plinth');
  let floorTop = 0;
  if (floor && plinth) {
    bounds.setFromObject(floor);
    floorTop = bounds.max.y;
    const floorThickness = floorTop - bounds.min.y;
    floor.position.y -= floorTop;
    plinth.position.y -= bounds.setFromObject(plinth).max.y + floorThickness;
  }

  separateOfficeCeiling(T, hallRoot);
  for (const object of hallRoot.children) {
    const data = object.userData;
    // These details were exported as walls, but belong to the removable roof.
    if (ROOF_DETAILS.test(object.name)) data.Hall_Layer = 'roof';
    if (data.Hall_Layer === 'envelope') {
      // Open the front elevation in cutaway. The rear and left walls carrying
      // the fans stay in place, along with their attached hardware.
      data.Hide_In_Cutaway = bounds.setFromObject(object).getCenter(center).z >= 5.65
        || /^Office_AC_|^ac_(?:unit|grill)/.test(object.name);
    }
    if (data.Hall_Floor_Mounted) object.position.y -= floorTop;
    if (/^(?:RF3|SB)_Lamp_/.test(object.name)) data.Hall_Attached_To_Roof = true;
  }
  if (keepNativeScale) hallRoot.updateMatrixWorld(true);
  else fitProductionHall(T, hallRoot);
}

export default fitProductionHall;


