<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { ArrowLeft } from '@lucide/vue'
import { useFactoryStore } from '../stores/factory'
import { useTwinBridge } from '../composables/useTwinBridge'
import { theme } from '../composables/useTheme'
import { commandErrorMessage } from '../services/api'

const route = useRoute()
const store = useFactoryStore()
const frame = ref<HTMLIFrameElement>()
const lineStatus = computed(() => store.lineStatus(store.selectedLine))
useTwinBridge(frame, computed(() => store.devices), computed(() => store.connected), lineStatus)

// 三维查看器是独立页面，主题通过 postMessage 同步，避免切换时重新加载模型。
function sendTheme() {
  frame.value?.contentWindow?.postMessage({ type: 'twin-theme', theme: theme.value }, location.origin)
}
watch(theme, sendTheme)

let commandInFlight = false
let commandAwaitingState: { command: 'START' | 'STOP'; requestId: number; sentAt: number; target: Window } | undefined
watch(() => store.lastCommandAck(store.selectedLine), ack => {
  const pending = commandAwaitingState
  if (!pending || Date.now() - pending.sentAt > 10000 || !ack || ack.accepted || ack.command !== pending.command ||
      !(Date.parse(ack.timestamp) >= pending.sentAt)) return
  pending.target.postMessage({
    type: 'twin-line-command-result', requestId: pending.requestId, error: ack.reason || '设备拒绝了整线指令',
  }, location.origin)
  commandAwaitingState = undefined
})

async function onLineCommand(event: MessageEvent) {
  if (event.origin !== location.origin || event.source !== frame.value?.contentWindow) return
  const { type, command, requestId } = event.data ?? {}
  if (type !== 'twin-line-command' || (command !== 'START' && command !== 'STOP') ||
      !Number.isSafeInteger(requestId) || !event.source) return

  const target = event.source as Window
  const respond = (error = '') => target.postMessage({ type: 'twin-line-command-result', requestId, error }, location.origin)
  if (commandInFlight || !store.connected) {
    respond(commandInFlight ? '正在处理上一条整线指令' : '实时数据未连接')
    return
  }
  commandInFlight = true
  commandAwaitingState = { command, requestId, sentAt: Date.now(), target }
  try {
    await store.command(store.selectedLine, command)
  } catch (error) {
    commandAwaitingState = undefined
    respond(commandErrorMessage(error, '整线指令发送失败'))
  } finally {
    commandInFlight = false
  }
}
onMounted(() => window.addEventListener('message', onLineCommand))
onBeforeUnmount(() => window.removeEventListener('message', onLineCommand))

const stage = computed(() => {
  const value = Number(route.query.stage)
  return Number.isInteger(value) && value > 0 ? value : 0
})
const frameUrl = computed(() => {
  const base = '/continuous-factory-web/v43.html'
  if (route.query.demo === '1') {
    const requested = route.query.device
    const device = requested === 'AMR_001' || requested === 'TRAY_LIFT_001' ? requested : 'VISION_001'
    return base + '?demo=1&device=' + device
  }
  if (stage.value) return base + '?stage=' + stage.value
  if (typeof route.query.device === 'string') return base + '?device=' + encodeURIComponent(route.query.device)
  return base
})
</script>

<template>
  <div class="continuous-twin">
    <iframe
      ref="frame"
      class="continuous-twin__frame"
      :src="frameUrl"
      @load="sendTheme"
      title="精密机电连续制造数字孪生"
      loading="eager"
      allowfullscreen
    ></iframe>
    <RouterLink class="continuous-twin__back" to="/overview">
      <ArrowLeft />
      返回系统总览
    </RouterLink>
  </div>
</template>

<style scoped>
.continuous-twin{position:fixed;inset:0;z-index:100;background:#07111a}
.continuous-twin__frame{display:block;width:100vw;height:100vh;border:0;background:#07111a}
.continuous-twin__back{position:fixed;right:22px;bottom:18px;z-index:101;display:inline-flex;align-items:center;gap:7px;padding:9px 14px;border:1px solid rgba(39,215,199,.38);border-radius:5px;background:rgba(6,20,30,.9);color:#6cebdd;text-decoration:none;font-size:13px;backdrop-filter:blur(8px)}
.continuous-twin__back svg{width:16px;height:16px}
</style>
