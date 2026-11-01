import * as THREE from 'three'

// Telemetry retains two process segments; the delivered model is one full line.
// Shared process regions are explicitly distinguished from individual machines.
export const processModels: Record<string, { nodes: string[]; region?: boolean }> = {
  CONVEYOR_001: { nodes: ['CONVEYOR_001'] },
  MOTOR_001: { nodes: ['MOTOR_001'] },
  FEEDER_001: { nodes: ['FEEDER_001'] },
  VISION_001: { nodes: ['VISION_001'] },
  ROBOT_001: { nodes: ['PRESS_001'] },
  PACKER_001: { nodes: ['OUTFEED_001'], region: true },
  FEEDER_002: { nodes: ['OUTFEED_001'], region: true },
  CONVEYOR_002: { nodes: ['OUTFEED_001'], region: true },
  MOTOR_002: { nodes: ['OUTFEED_001'], region: true },
  WEIGH_002: { nodes: ['CHECKWEIGH_001'] },
  SORTER_002: { nodes: ['VISION_001'], region: true },
  PACKER_002: { nodes: ['PACKER_001', 'SEALER_001', 'TABLE_001'], region: true },
}

export function bindProcessModels(root: THREE.Object3D, assets: Map<string, THREE.Object3D[]>) {
  for (const [code, binding] of Object.entries(processModels)) {
    const nodes = binding.nodes.map(name => root.getObjectByName(name))
    if (nodes.every((node): node is THREE.Object3D => Boolean(node))) assets.set(code, nodes)
  }
}
