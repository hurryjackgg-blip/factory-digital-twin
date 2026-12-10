/**
 * 把 store 里的设备与遥测周期性推送给 iframe 里的三维页。
 *
 * 用法（TwinView / OverviewView）：
 *   const frame = ref<HTMLIFrameElement>()
 *   const { dispose } = useTwinBridge(frame, store.devices, store.connected, lineStatus)
 *
 * 协议（postMessage，同源）：
 *   父 → 子：{ type: 'twin-snapshot', payload: TwinSnapshot }
 *   子 → 父：{ type: 'continuous-twin-ready' } / { type: 'twin-request' } / { type: 'twin-ack' }
 */
import { onBeforeUnmount, watch, type ComputedRef, type Ref } from 'vue'
import { buildTwinSnapshot, shouldPublish, type TwinSnapshot } from '../twin/bridge'

export type TwinBridgeDevice = {
  deviceCode: string
  deviceName?: string
  status: string
  timestamp?: string
  metrics?: Record<string, unknown>
}

type RefLike<T> = Ref<T> | ComputedRef<T>

const SNAPSHOT_INTERVAL_MS = 1000

export function useTwinBridge(
  frame: RefLike<HTMLIFrameElement | undefined>,
  devices: RefLike<TwinBridgeDevice[]>,
  connected: RefLike<boolean>,
  lineStatus: RefLike<string>,
) {
  let previous: TwinSnapshot | null = null
  let ready = false
  let ticking: number | undefined
  let acknowledged = false

  function currentSnapshot(): TwinSnapshot {
    return buildTwinSnapshot({
      devices: devices.value.map(device => ({
        code: device.deviceCode,
        name: device.deviceName,
        status: device.status,
        metrics: device.metrics || {},
        ts: Date.parse(device.timestamp || '') || 0,
      })),
      connected: connected.value,
      lineStatus: lineStatus.value,
    })
  }

  function publish(force = false) {
    const target = frame.value?.contentWindow
    if (!target || !ready) return
    const snapshot = currentSnapshot()
    if (!force && !shouldPublish(previous, snapshot)) return
    previous = snapshot
    try {
      target.postMessage({ type: 'twin-snapshot', payload: snapshot }, window.location.origin)
    } catch (error) {
      console.warn('[twin-bridge] postMessage 失败', error)
    }
  }

  function onMessage(event: MessageEvent) {
    if (event.origin !== window.location.origin) return
    const data = event.data as { type?: string } | null
    if (!data || typeof data !== 'object') return
    if (data.type === 'continuous-twin-ready' || data.type === 'twin-request') {
      ready = true
      publish(true)
      return
    }
    if (data.type === 'twin-ack') acknowledged = true
  }

  window.addEventListener('message', onMessage)
  ticking = window.setInterval(() => publish(false), SNAPSHOT_INTERVAL_MS)
  const stop = watch([devices, connected, lineStatus], () => publish(false), { deep: false })

  function dispose() {
    window.removeEventListener('message', onMessage)
    if (ticking) window.clearInterval(ticking)
    ticking = undefined
    stop()
  }

  onBeforeUnmount(dispose)

  return {
    publish,
    dispose,
    get acknowledged() { return acknowledged },
  }
}
