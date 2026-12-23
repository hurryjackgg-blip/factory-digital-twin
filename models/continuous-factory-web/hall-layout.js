/**
 * hall-layout.js
 *
 * 方案 B 厂房（42m×12m，右侧带 10m 办公区）替换原厂房后的布局标定。
 *
 * 网页在加载 factory-hall-active.glb 后会调用本函数，让厂房在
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
const OFFICE_ROOF_PART = /^(?:office_roof|office_parapet|S12_parapet_cap|S12_roof_rib_[1-4])$/;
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

const DELIVERED_FACADE = /^(?:hall_front|office_block|office_(?:band|base_band|entrance|frame_bottom|frame_top|mullion|window)|window_(?:bottom|top|glass|mullion|sill)|entrance_(?:frame|canopy)|canopy(?:_post|_lip)?|door_(?:frame_l|frame_r|lintel)|wall_light|sign_board|Text|base_band|hall_band|downpipe|ac_(?:unit|grill))$/;
const DELIVERED_TRIM = /^(?:S12_(?!roof_rib_|parapet_cap$)|S1[3457]_|S2[45]_|卷帘门_新_)/;
const OLD_FACADE_TRIM = /^(?:slat(?:\.\d{3})?$|Roller_|Office_(?:Door_|Handle|KickPlate|Lock|Keyway|Closer|Threshold|sign_lettering|joint_downpipe|joint_gutter))/;
const GROUNDED_FACADE = /^(?:entrance_frame$|office_entrance$|canopy_post$|door_frame_[lr]$|卷帘门_新_|S13_门(?:扇_[左右下]|中缝)$)/;
const FLOOR_TRIM = /^(?:S12_post_base_|S13_门槛$|S14_地弹簧盖板_|S17_入口平台)/;

const WEST_WINDOW_PART = /^(?:side_(?:frame_(?:bottom|top)|glass|mullion)(?:\.00[12])?|S26_W(?:0|00[12])_.+)$/;
const WEST_WINDOW_TEMPLATE = /^(?:side_(?:frame_(?:bottom|top)|glass|mullion)\.001|S26_W001_.+)$/;

function installWestWindows(T, production, hall, getName, datumOffset) {
  const template = production.children.filter(object => WEST_WINDOW_TEMPLATE.test(getName(object)));
  const center = template.find(object => getName(object) === 'side_glass.001');
  if (!center?.isMesh || template.length < 12) return;

  // Only the complete middle S26 assembly was included in the v46 GLB.
  // Reuse it at the web hall's flanking positions to preserve fan clearance.
  const bounds = object => new T.Box3().setFromObject(object, true);
  const centerZ = bounds(center).getCenter(new T.Vector3()).z;
  const positions = ['side_glass', 'side_glass001', 'side_glass002'].map(name => hall.getObjectByName(name));
  if (positions.some(object => !object)) return;
  const offsets = positions.map(object => bounds(object).getCenter(new T.Vector3()).z - centerZ);

  for (const object of [...hall.children]) {
    if (WEST_WINDOW_PART.test(getName(object))) object.removeFromParent();
  }
  // Move the source to the middle after making both unshifted copies.
  for (const index of [0, 2, 1]) {
    for (const source of template) {
      const object = index === 1 ? source : source.clone();
      const originalName = getName(source);
      const suffix = index ? '.' + String(index).padStart(3, '0') : '';
      const name = originalName.replace(/^S26_W001_/, 'S26_W' + (suffix.slice(1) || '0') + '_')
        .replace(/\.001$/, suffix);
      object.name = name;
      object.userData.name = name;
      object.userData.Hall_Layer = 'envelope';
      object.position.y += datumOffset;
      object.position.z += offsets[index];
      hall.add(object);
    }
  }
}

function correctDeliveredGlass(hall) {
  const materials = new Map();
  const correct = material => {
    if (material.name !== 'S17_glass_reflective' || !material.emissive) return material;
    if (!materials.has(material)) {
      // The export flattened Blender's tinted shader to pure white emission.
      // Keep the authored base color and reflections without that added light.
      const glass = material.clone();
      glass.emissive.setRGB(0, 0, 0);
      glass.emissiveIntensity = 0;
      materials.set(material, glass);
    }
    return materials.get(material);
  };
  hall.traverse(object => {
    if (!object.isMesh) return;
    object.material = Array.isArray(object.material) ? object.material.map(correct) : correct(object.material);
  });
}

export function installDeliveredFacade(T, production, hall) {
  const delivered = new Map(production.children.map(object => [object.userData.name ?? object.name, object]));
  const sourceWall = delivered.get('hall_front');
  const targetWall = hall.getObjectByName('hall_front');
  if (!sourceWall || !targetWall || !['S24_W0_固定扇', 'S25_W0_平开扇', 'entrance_frame',
    '卷帘门_新_05', 'office_block', 'Text'].every(name => delivered.has(name))) return false;

  const bounds = object => new T.Box3().setFromObject(object, true);
  const datumOffset = bounds(targetWall).max.y - bounds(sourceWall).max.y;
  const floorY = bounds(targetWall).min.y;
  const getName = object => object.userData.name ?? object.name;
  const replaced = new Set([...delivered.keys()].filter(name => DELIVERED_FACADE.test(name.replace(/\.\d{3}$/, ''))));
  for (const object of [...hall.children]) {
    const name = object.userData.name ?? object.name;
    if (replaced.has(name) || OLD_FACADE_TRIM.test(name) || /^downpipe(?:\.\d{3})?$/.test(name)) {
      object.removeFromParent();
    }
  }

  for (const [name, object] of delivered) {
    const stem = name.replace(/\.\d{3}$/, '');
    if (!replaced.has(name) && !DELIVERED_TRIM.test(name)) continue;

    hall.add(object);
    object.userData.Hall_Layer = 'envelope';
    if (/^S12_(?:ceiling_|led_)/.test(name)) object.userData.Hall_Attached_To_Roof = true;

    if (FLOOR_TRIM.test(name)) {
      object.position.y += floorY;
    } else if (GROUNDED_FACADE.test(stem)) {
      // The GLB uses the Blender floor datum. Keep the top aligned to the
      // fitted frontage and bring the bottom down to the web walking surface.
      const box = bounds(object);
      const height = box.max.y - box.min.y;
      const fittedHeight = box.max.y + datumOffset - floorY;
      const clearance = /^office_entrance$|^S13_门/.test(stem) ? .02 : 0;
      if (height > 0 && fittedHeight > clearance) {
        const ratio = (fittedHeight - clearance) / height;
        // Scale along the hall's vertical axis, even for rotated shutter meshes.
        const fit = new T.Matrix4().makeScale(1, ratio, 1);
        fit.elements[13] = floorY + clearance - box.min.y * ratio;
        object.applyMatrix4(fit);
      }
    } else {
      object.position.y += datumOffset;
    }
  }
  installWestWindows(T, production, hall, getName, datumOffset);
  correctDeliveredGlass(hall);
  return true;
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
 * @param {object} T three.js 命名空间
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


