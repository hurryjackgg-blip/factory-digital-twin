export const TWIN_BRIDGE_VERSION: number
export const TWIN_STALE_MS: number
export const TWIN_MAX_HZ: number
export const TWIN_METRIC_KEYS: readonly string[]
export const TWIN_STATUS_LABELS: Record<string, string>
export const TWIN_NAME_MAX: number

export type TwinMetricValue = number | boolean | string

export type TwinDeviceInput = {
  code: string
  name?: string
  status: string
  metrics?: Record<string, unknown>
  ts?: number
}

export type TwinDeviceState = {
  code: string
  name: string
  status: string
  metrics: Record<string, TwinMetricValue>
  ts: number
  stale: boolean
}

export type TwinSnapshot = {
  v: number
  ts: number
  connected: boolean
  lineStatus: string
  devices: TwinDeviceState[]
}

export type TwinSummary = {
  total: number
  running: number
  stopped: number
  fault: number
  interlock: number
  offline: number
  stale: number
}

export function sanitizeMetrics(metrics: unknown): Record<string, TwinMetricValue>
export function sanitizeName(value: unknown, fallback?: string): string
export function toDeviceState(device: TwinDeviceInput, now?: number): TwinDeviceState
export function buildTwinSnapshot(input?: {
  devices?: TwinDeviceInput[]
  connected?: boolean
  lineStatus?: string
  now?: number
}): TwinSnapshot
export function isValidSnapshot(payload: unknown): payload is TwinSnapshot
export function shouldPublish(
  previous: TwinSnapshot | null | undefined,
  next: TwinSnapshot | null | undefined,
  minIntervalMs?: number,
): boolean
export function summarizeDevices(snapshot: TwinSnapshot | null | undefined): TwinSummary
