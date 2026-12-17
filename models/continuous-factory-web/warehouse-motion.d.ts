export const BATCH_SIZE: number
export const WORKPIECE_CYCLE_SECONDS: number
export const RESERVE_CAPACITY: number
export const WAREHOUSE_CAPACITY: number
export function warehouseState(runtime: number, workpieceDuration?: number): {
  batch: number
  transfer: number
  phase: string
  reservePhase: string
  reserves: number
  filling: number
  stored: number
  received: number
}
