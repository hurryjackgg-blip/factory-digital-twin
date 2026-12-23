export const BATCH_SIZE: number
export const WORKPIECE_CYCLE_SECONDS: number
export const TRANSFER_DURATION: number
export const RESERVE_CAPACITY: number
export const OUTFEED_CELL_ORDER: readonly (readonly [number, number])[]
export const WAREHOUSE_BAYS_PER_ROW: number
export const WAREHOUSE_LEVEL_COUNT: number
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
