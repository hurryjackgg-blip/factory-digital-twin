import * as THREE from 'three'

/** Frame equipment only: exported floors/cameras must not shrink the subject. */
export function equipmentBounds(root: THREE.Object3D): THREE.Box3 {
  root.updateWorldMatrix(true, true)
  const equipment = new THREE.Box3()
  const fallback = new THREE.Box3()
  root.traverse(node => {
    if (!(node instanceof THREE.Mesh)) return
    let owner: THREE.Object3D | null = node
    let device = false
    while (owner) {
      if (!owner.visible || /^(ground|floor)([._]|$)|^PACK_FLOOR$/i.test(owner.name)) return
      device ||= Boolean(owner.userData.deviceCode)
      if (owner === root) break
      owner = owner.parent
    }
    node.geometry.computeBoundingBox()
    if (!node.geometry.boundingBox) return
    const bounds = node.geometry.boundingBox.clone().applyMatrix4(node.matrixWorld)
    fallback.union(bounds)
    if (device) equipment.union(bounds)
  })
  return equipment.isEmpty() ? fallback : equipment
}

export function normalizeEquipment(model: THREE.Object3D): { root: THREE.Group; bounds: THREE.Box3 } {
  const root = new THREE.Group()
  root.add(model)
  const bounds = equipmentBounds(root)
  if (bounds.isEmpty()) return { root, bounds }
  const size = bounds.getSize(new THREE.Vector3())
  const center = bounds.getCenter(new THREE.Vector3())
  // Keep the model's proportions and internal animation/picking transforms intact.
  const scale = 12 / Math.max(size.x, size.y, size.z, 0.001)
  root.scale.setScalar(scale)
  root.position.set(-center.x * scale, -bounds.min.y * scale, -center.z * scale)
  return { root, bounds: equipmentBounds(root) }
}

/** Fit all eight corners, accounting for aspect ratio and perspective depth. */
export function fittedView(bounds: THREE.Box3, aspect: number, fov: number, viewDirection = new THREE.Vector3(1, 0.7, 1.6), padding = 1.25) {
  const target = bounds.getCenter(new THREE.Vector3())
  const direction = viewDirection.clone().normalize()
  const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), direction).normalize()
  const up = new THREE.Vector3().crossVectors(direction, right)
  const vertical = Math.tan(THREE.MathUtils.degToRad(fov) / 2)
  const horizontal = vertical * Math.max(aspect, 0.01)
  let distance = 0
  for (const x of [bounds.min.x, bounds.max.x]) {
    for (const y of [bounds.min.y, bounds.max.y]) {
      for (const z of [bounds.min.z, bounds.max.z]) {
        const point = new THREE.Vector3(x, y, z).sub(target)
        const depth = point.dot(direction)
        distance = Math.max(distance, depth + Math.abs(point.dot(right)) * padding / horizontal,
          depth + Math.abs(point.dot(up)) * padding / vertical)
      }
    }
  }
  const radius = bounds.getSize(new THREE.Vector3()).length() / 2
  return { target, position: target.clone().addScaledVector(direction, distance), distance, radius }
}

/** Small motors/belts need surrounding space to keep the camera outside guards. */
export function deviceView(bounds: THREE.Box3, lineBounds: THREE.Box3, aspect: number, fov: number) {
  const size = bounds.getSize(new THREE.Vector3())
  const lineSpan = Math.max(...lineBounds.getSize(new THREE.Vector3()).toArray())
  const context = Math.max(lineSpan * .28, size.length() * .5)
  size.max(new THREE.Vector3(context, context * .8, context * .8))
  const frame = new THREE.Box3().setFromCenterAndSize(bounds.getCenter(new THREE.Vector3()), size)
  return fittedView(frame, aspect, fov, new THREE.Vector3(0, 1, 1.6), 1.4)
}
