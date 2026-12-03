function scaleAlongLine(T, object, anchor, factor) {
  const transform = new T.Matrix4().makeScale(factor, 1, 1);
  transform.elements[12] = anchor * (1 - factor);
  object.matrix.copy(object.parent.matrixWorld).invert().multiply(transform).multiply(object.matrixWorld);
  object.matrixAutoUpdate = false;
  object.matrixWorldNeedsUpdate = true;
}

function moveInWorld(T, object, x, y, z) {
  const position = object.getWorldPosition(new T.Vector3()).add(new T.Vector3(x, y, z));
  object.position.copy(object.parent.worldToLocal(position));
}

function addOverheadSupport(T, cabinet, rail, component, name, width) {
  const mount = new T.Box3().setFromObject(component, true);
  const height = rail.min.y - mount.max.y;
  if (height <= 0) return;

  const center = mount.getCenter(new T.Vector3());
  center.x = rail.getCenter(new T.Vector3()).x;
  center.y = (rail.min.y + mount.max.y) / 2;
  const support = new T.Mesh(
    new T.BoxGeometry(width, height + .012, .06),
    new T.MeshStandardMaterial({ color: 0xc4cbd1, roughness: .58, metalness: .28 }),
  );
  support.name = name;
  // Keep the support square in world space after adjusting the cabinet width.
  const worldMatrix = new T.Matrix4().makeTranslation(center.x, center.y, center.z);
  support.matrix.copy(cabinet.matrixWorld).invert().multiply(worldMatrix);
  support.matrixAutoUpdate = false;
  cabinet.add(support);
}

export function fitInspectionStation(T, production) {
  const cabinet = production.getObjectByName('AQA-021-A01-');
  const rollerEnd = production.getObjectByName('滚筒输送带_模块16');
  const cameraMount = cabinet?.getObjectByName('AQA-021-实体1-3-1');
  const cameras = ['AQA-021-PG_Flea2-1', 'AQA-021-PG_Flea2-2'].map(name => cabinet?.getObjectByName(name));
  const light = cabinet?.getObjectByName('AQA-021-光源001');
  const fixture = cabinet?.getObjectByName('AQA-021-A01-40dd');
  if (!cabinet || !rollerEnd || !cameraMount || cameras.some(camera => !camera) || !light || !fixture) return;

  production.updateMatrixWorld(true);

  // Shorten only the overhang beyond the pick point, anchoring the upstream joint.
  const rollerStart = new T.Box3().setFromObject(rollerEnd).min.x;
  scaleAlongLine(T, rollerEnd, rollerStart, .70);

  // Clear the wrist and the carried workpiece while keeping their tracks intact.
  for (const object of [cameraMount, ...cameras]) moveInWorld(T, object, 0, .20, -.23);
  moveInWorld(T, light, 0, .30, -.23);
  moveInWorld(T, fixture, 0, -.006, 0);

  // Widen the opening about the existing scan position.
  const scan = production.getObjectByName('VIS_SCAN_LINE');
  const inspectionCenter = scan?.getWorldPosition(new T.Vector3()).x ?? 5.865;
  scaleAlongLine(T, cabinet, inspectionCenter, 1.25);
  cabinet.updateMatrixWorld(true);

  const overheadRail = cabinet.getObjectByName('AQA-021-一体式机架5x2dd');
  if (!overheadRail) return;
  const rail = new T.Box3().setFromObject(overheadRail, true);
  addOverheadSupport(T, cabinet, rail, cameraMount, '视觉检测相机安装支座', .08);
  addOverheadSupport(T, cabinet, rail, light, '视觉检测光源安装支座', .04);
}
