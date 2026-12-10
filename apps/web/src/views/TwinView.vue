<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { ArrowLeft } from '@lucide/vue'
import { useFactoryStore } from '../stores/factory'
import { useTwinBridge } from '../composables/useTwinBridge'
import { theme } from '../composables/useTheme'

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

const stage = computed(() => {
  const value = Number(route.query.stage)
  return Number.isInteger(value) && value > 0 ? value : 0
})
const frameUrl = computed(() => stage.value
  ? `/continuous-factory-web/v43.html?stage=${stage.value}`
  : typeof route.query.device === 'string'
    ? `/continuous-factory-web/v43.html?device=${encodeURIComponent(route.query.device)}`
    : '/continuous-factory-web/v43.html')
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
