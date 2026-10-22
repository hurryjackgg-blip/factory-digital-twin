import * as THREE from 'three'

export type EquipmentFrame = { root: THREE.Object3D; bounds: THREE.Box3 }
export type FittedView = { position: THREE.Vector3; target: THREE.Vector3; radius: number; distance: number }

/** Center a delivered GLB on the factory floor and keep it within a practical display scale. */
export function normalizeEquipment(root: THREE.Object3D): EquipmentFrame {
  root.updateMatrixWorld(true)
  let bounds = new THREE.Box3().setFromObject(root)
  const initialSize = bounds.getSize(new THREE.Vector3())
  const horizontal = Math.max(initialSize.x, initialSize.z)
  if (horizontal > 32 || (horizontal > 0 && horizontal < 4)) {
    root.scale.multiplyScalar(16 / horizontal)
    root.updateMatrixWorld(true)
    bounds = new THREE.Box3().setFromObject(root)
  }
  const center = bounds.getCenter(new THREE.Vector3())
  root.position.x -= center.x
  root.position.z -= center.z
  root.position.y -= bounds.min.y
  root.updateMatrixWorld(true)
  return { root, bounds: new THREE.Box3().setFromObject(root) }
}

/** Compute a camera position that frames the whole delivered line from a three-quarter angle. */
export function fittedView(bounds: THREE.Box3, aspect: number, fov: number): FittedView {
  const size = bounds.getSize(new THREE.Vector3())
  const center = bounds.getCenter(new THREE.Vector3())
  const radius = Math.max(size.length() / 2, .1)
  const vertical = THREE.MathUtils.degToRad(fov)
  const horizontal = 2 * Math.atan(Math.tan(vertical / 2) * Math.max(aspect, .1))
  const limiting = Math.max(Math.min(vertical, horizontal), .15)
  const distance = radius / Math.sin(limiting / 2) * 1.18
  const direction = new THREE.Vector3(1, .72, 1.12).normalize()
  const target = center.clone()
  target.y = Math.max(center.y, bounds.min.y + size.y * .34)
  const position = target.clone().addScaledVector(direction, distance)
  return { position, target, radius, distance }
}
