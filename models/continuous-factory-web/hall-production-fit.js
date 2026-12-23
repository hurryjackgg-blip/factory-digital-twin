function closeRoofJunction(T, root) {
  const workshop = root.getObjectByName('hall_roof');
  const warehouse = root.getObjectByName('office_roof');
  const warehouseWall = root.getObjectByName('office_block');
  if (!workshop || !warehouse || !warehouseWall || !root.getObjectByName('S43_roof_ribs_front')) return;

  const bounds = object => new T.Box3().setFromObject(object, true);
  const pitched = bounds(workshop);
  const flat = bounds(warehouse);
  const wall = bounds(warehouseWall);
  const jointX = flat.min.x;
  const ridgeZ = (pitched.min.z + pitched.max.z) / 2;
  const top = flat.min.y + .02;
  const ray = new T.Raycaster(new T.Vector3(pitched.max.x - .07, Math.max(pitched.max.y, flat.max.y) + 1, 0),
    new T.Vector3(0, -1, 0));
  const roofY = z => {
    ray.ray.origin.z = z;
    return ray.intersectObject(workshop, true)[0]?.point.y;
  };
  const ridgeY = roofY(ridgeZ);
  if (ridgeY === undefined || ridgeY <= top) return;

  const x = jointX + .02;
  const material = Array.isArray(warehouse.material) ? warehouse.material[0] : warehouse.material;
  for (const [side, edgeZ] of [['rear', wall.min.z], ['front', wall.max.z]]) {
    const edgeY = roofY(edgeZ);
    if (edgeY === undefined || edgeY >= flat.min.y) continue;
    // Fit a metal closure under the flat roof and just inside the pitched
    // sheet. Both overlaps keep the joint closed at grazing camera angles.
    const inset = .04;
    const tipZ = edgeZ + (ridgeZ - edgeZ) * (top + inset - edgeY) / (ridgeY - edgeY);
    const profile = new T.Shape();
    profile.moveTo(edgeZ, edgeY - inset);
    profile.lineTo(tipZ, top);
    profile.lineTo(edgeZ, top);
    profile.closePath();
    const closure = new T.Mesh(new T.ExtrudeGeometry(profile, { depth: .055, bevelEnabled: false }), material);
    closure.name = 'roof_junction_closure_' + side;
    closure.userData.Hall_Layer = 'roof';
    closure.rotation.y = -Math.PI / 2;
    closure.position.x = x;
    closure.updateMatrix();
    closure.applyMatrix4(root.matrixWorld.clone().invert());
    root.add(closure);
  }
}

// Fit the building envelope to the full production line without scaling machines
// or distorting the fans, their circular wall openings, and fire fixtures.
function fitFullProductionHall(T, root) {
  if (root.userData.FullProductionFit) return root.userData.FullProductionFit;
  root.updateMatrixWorld(true);
  // Keep the outermost equipment close to the wall (about 5 cm at the rear),
  // rather than reserving a passage behind the machines.
  const halfLength = 11.72, rear = -5.87, front = 4.76;
  const oldHalfLength = 10.88, oldRear = -4.05, oldFront = 4.35;
  const dx = halfLength - oldHalfLength;
  const dzRear = rear - oldRear, dzFront = front - oldFront;
  // Grow in strips near the end walls, beyond both rear fan cutouts.
  const mapX = x => x + Math.sign(x)*dx*Math.max(0,Math.min(1,(Math.abs(x)-9.9)/.6));
  // Keep a rigid strip around each end-wall fan hole. Only the middle of
  // the end walls grows; the circular cutouts retain their diameter.
  const mapZ = z => z < -2.75 ? z + dzRear : z > 3.05 ? z + dzFront
    : z + dzRear + (z + 2.75) / 5.8 * (dzFront - dzRear);
  const roofZ = z => rear + (z - oldRear) * (front - rear) / (oldFront - oldRear);
  const inverse = new T.Matrix4(), vertex = new T.Vector3();
  const rigidGroups = new Map();
  const objects = [...root.children];
  // Lamp bodies and suspension parts share one displacement per luminaire.
  for (const object of objects) {
    const id = object.name.match(/^(?:RF3|SB)_Lamp_(\d+)_/)?.[1];
    if (id && !rigidGroups.has(id)) {
      const c = new T.Box3().setFromObject(object).getCenter(new T.Vector3());
      rigidGroups.set(id, new T.Vector3(mapX(c.x)-c.x, 0, roofZ(c.z)-c.z));
    }
  }
  for (const object of objects) {
    const bounds = new T.Box3().setFromObject(object);
    if (bounds.isEmpty()) continue;
    const rigid = /^(?:RF3|EM5)_Fan_|^(?:RF3|SB)_Lamp_/.test(object.name)
      || object.userData.Equipment_ID==='hall_fire_safety';
    if (!rigid) {
      object.traverse(mesh => {
        if (!mesh.isMesh) return;
        mesh.geometry = mesh.geometry.clone();
        inverse.copy(mesh.matrixWorld).invert();
        const p = mesh.geometry.getAttribute('position');
        const isRoof = object.userData.Hall_Layer==='roof';
        for (let i=0; i<p.count; i++) {
          vertex.fromBufferAttribute(p,i).applyMatrix4(mesh.matrixWorld);
          vertex.x=mapX(vertex.x);
          vertex.z=(isRoof ? roofZ : mapZ)(vertex.z);
          vertex.applyMatrix4(inverse);p.setXYZ(i,vertex.x,vertex.y,vertex.z);
        }
        p.needsUpdate=true;
        mesh.geometry.computeVertexNormals();
        mesh.geometry.computeBoundingBox();mesh.geometry.computeBoundingSphere();
      });
    } else {
      const c=bounds.getCenter(new T.Vector3());
      const lampId=object.name.match(/^(?:RF3|SB)_Lamp_(\d+)_/)?.[1];
      let shift=lampId ? rigidGroups.get(lampId).clone()
        : new T.Vector3(mapX(c.x)-c.x,0,mapZ(c.z)-c.z);
      // Use one fixed displacement for every component of a fan and its rear
      // guard; moving individual bolt centres would pull the assembly apart.
      const fanId=object.name.match(/^(?:RF3|EM5)_Fan_(\d+)_/)?.[1];
      if (fanId !== undefined) {
        const n=Number(fanId);
        shift.set(n<2?-dx:0,0,
          n<2?(n===0?dzFront:dzRear):dzRear);
      }
      // Keep each fire cabinet and its extinguishers together and symmetric.
      if(object.userData.Equipment_ID==='hall_fire_safety')
        shift.set(mapX(Math.sign(c.x)*9.3)-Math.sign(c.x)*9.3,0,dzRear);
      const origin=object.getWorldPosition(new T.Vector3());
      object.position.copy(object.parent.worldToLocal(origin.add(shift)));
      object.updateMatrixWorld(true);
    }
  }
  root.updateMatrixWorld(true);
  closeRoofJunction(T, root);
  root.updateMatrixWorld(true);
  const result={outer:{left:-halfLength,right:halfLength,rear,front},
    inner:{left:-halfLength+.204,right:halfLength-.204,rear:rear+.21,front:front-.21},
    equipmentTransformsPreserved:true,rigidFansAndFireFixtures:true};
  root.userData.FullProductionFit=result;
  return result;
}

// Run after prepareSchemeBHall and prepareExhaustFans. These adjustments are
// made at load time, keeping the authored GLB and Blender source intact.
export function fitReviewedProductionHall(T, root) {
  if (root.userData.FullProductionFit) return root.userData.FullProductionFit;
  root.updateMatrixWorld(true);
  const fixtures=root.children.filter(o=>o.userData.Equipment_ID==='hall_fire_safety');
  const bounds=items=>{const b=new T.Box3();items.forEach(o=>b.expandByObject(o));return b;};
  const move=(object,delta)=>{
    const origin=object.getWorldPosition(new T.Vector3()).add(delta);
    object.position.copy(object.parent.worldToLocal(origin));
    object.updateMatrixWorld(true);
  };
  const floor=root.getObjectByName('floor_slab');
  const floorBox=new T.Box3().setFromObject(floor);
  const floorThickness=floorBox.max.y-floorBox.min.y;
  // Older assets omit this mounting flag, leaving the equipment 0.14 m high.
  for(const object of fixtures)if(!object.userData.Hall_Floor_Mounted){
    move(object,new T.Vector3(0,-floorThickness,0));
    object.userData.Hall_Floor_Mounted=true;
  }
  const cabinets=fixtures.filter(o=>o.name.startsWith('110'));
  for(const side of [-1,1]){
    const parts=cabinets.filter(o=>Math.sign(bounds([o]).getCenter(new T.Vector3()).x)===side);
    if(!parts.length)continue;
    const dx=side*9.3-bounds(parts).getCenter(new T.Vector3()).x;
    parts.forEach(o=>move(o,new T.Vector3(dx,0,0)));
  }
  for(const [suffix,target]of [['001',-9.4768],['004',-9.1232],['005',9.4768],['008',9.1232]]){
    const body=fixtures.find(o=>o.name==='extinguisher_body'+suffix);
    if(!body)continue;
    const dx=target-bounds([body]).getCenter(new T.Vector3()).x;
    fixtures.filter(o=>o.name==='extinguisher_body'+suffix||o.name==='extinguisher_detail'+suffix)
      .forEach(o=>move(o,new T.Vector3(dx,0,0)));
  }
  return fitFullProductionHall(T,root);
}
