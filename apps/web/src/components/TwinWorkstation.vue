<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { ArrowUpRight, Crosshair, Expand, Layers3, Pause, Play, RotateCcw } from '@lucide/vue'
import ThreeScene from './ThreeScene.vue'
import { processModels } from './modelBindings'
import { isDynamicMetric, metricName, metricUnit, statusLabel, useFactoryStore } from '../stores/factory'
import { commandErrorMessage } from '../services/api'

const props = withDefaults(defineProps<{ compact?: boolean }>(), { compact: false })
const store = useFactoryStore(), route = useRoute()
const scene = ref<InstanceType<typeof ThreeScene>>(), workspace = ref<HTMLElement>()
const selected = ref(''), mappedCodes = ref<string[]>([]), pending = ref(''), feedback = ref(''), sentAt = ref(0)
const sentCommand = ref('')
const view = ref<'overview' | 'front' | 'top'>('overview'), timedOut = ref(false)
let timeout: ReturnType<typeof setTimeout> | undefined
const device = computed(() => store.devices.find(item => item.deviceCode === selected.value))
const lineStatus = computed(() => store.lineStatus(store.selectedLine))
const mode = computed(() => String(store.safetyController?.metrics.mode || 'AUTO'))
const metrics = computed(() => Object.entries(device.value?.metrics || {}).filter(([key, value]) => isDynamicMetric(key, value)).slice(0, 4))
const selectedHasModel = computed(() => mappedCodes.value.includes(selected.value))
const selectedIsRegion = computed(() => Boolean(processModels[selected.value]?.region))
const acknowledgement = computed(() => store.currentLine.sourceLines.map(code => store.commandAcks[code]).filter(ack => ack && ack.command === sentCommand.value && Date.parse(ack.timestamp) >= sentAt.value))
const ackText = computed(() => {
  if (!sentAt.value) return ''
  if (acknowledgement.value.length) {
    const text=acknowledgement.value.map(ack => `${ack.lineCode === 'LINE_001' ? '前段' : '后段'}：${ack.accepted ? '已执行' : '拒绝'} · ${ack.reason}`).join('；')
    return acknowledgement.value.length<store.currentLine.sourceLines.length ? `${text}；${timedOut.value?'其余工段回执超时，请检查设备链路':'等待其余工段回执…'}` : text
  }
  return timedOut.value ? '尚未收到设备回执，请检查模拟器与通信链路' : '指令已发送，等待设备执行回执…'
})
watch(() => route.query.device, code => { if (!props.compact && typeof code === 'string') selected.value = code }, { immediate: true })
watch(acknowledgement, acks => { if (acks.length === store.currentLine.sourceLines.length && timeout) clearTimeout(timeout) })
function choose(code: string) { selected.value = code; if (mappedCodes.value.includes(code)) scene.value?.focusDevice(code) }
function ready(codes: string[]) { mappedCodes.value = codes; if (selected.value) scene.value?.focusDevice(selected.value) }
function changeView(value: 'overview' | 'front' | 'top') { view.value = value; scene.value?.setView(value) }
async function fullscreen() {
  try { if (document.fullscreenElement) await document.exitFullscreen(); else await workspace.value?.requestFullscreen() }
  catch { feedback.value = '浏览器未允许全屏，请使用浏览器全屏查看' }
}
async function control(command: 'START' | 'STOP') {
  pending.value = command; sentCommand.value = command; feedback.value = ''; timedOut.value = false; sentAt.value = 0
  if (timeout) clearTimeout(timeout)
  try {
    const sent = Date.now(); await store.command(store.selectedLine, command); sentAt.value = sent
    timeout = setTimeout(() => { timedOut.value = true }, 8000)
  } catch (error) { feedback.value = commandErrorMessage(error) }
  finally { pending.value = '' }
}
function format(value: unknown) { return typeof value === 'number' ? value.toLocaleString('zh-CN', { maximumFractionDigits: 2 }) : String(value) }
onBeforeUnmount(() => { if (timeout) clearTimeout(timeout) })
</script>

<template>
  <section ref="workspace" class="workstation" :class="{compact}">
    <div class="digital-stage">
      <ThreeScene ref="scene" :compact="compact" :running="lineStatus==='RUNNING'" :fault="lineStatus==='FAULT'" :devices="store.devices" :connected="store.connected" :selected-code="selected" @select="choose" @ready="ready"/>
      <div class="stage-caption"><span class="eyebrow">DIGITAL TWIN / LIVE</span><h2>精密机电连续制造线</h2><p>设备状态驱动 · 连续工艺与 42 × 12 m 厂房环境</p></div>
      <div class="stage-top-actions"><span :class="['status',lineStatus]">{{ statusLabel(lineStatus) }}</span><button class="stage-icon" title="全屏查看产线" @click="fullscreen"><Expand/></button></div>
      <div v-if="selected" class="asset-caption"><Crosshair/><div><b>{{ device?.deviceName || selected }}</b><small>{{ selectedHasModel ? (selectedIsRegion ? '工序区域已定位 · 实时参数同步' : '模型已定位 · 实时参数同步') : '暂无模型映射，显示遥测数据' }}</small></div><button title="取消设备选择" @click="selected=''">×</button></div>
      <div class="camera-dock" aria-label="模型视角"><span><Layers3/>视角</span><button v-for="item in (['overview','front','top'] as const)" :key="item" :class="{active:view===item}" @click="changeView(item)">{{ {overview:'全线',front:'正视',top:'俯视'}[item] }}</button><button class="reset-view" title="复位视角" @click="changeView('overview')"><RotateCcw/></button><RouterLink v-if="compact" to="/twin">进入工作台 <ArrowUpRight/></RouterLink></div>
      <span class="orbit-hint">拖动旋转 · 滚轮缩放 · 点击定位</span>
    </div>

    <aside class="workstation-rail">
      <header><span class="eyebrow">LINE INTELLIGENCE</span><h3>{{ device ? '设备运行详情' : '产线实时状态' }}</h3><span class="live-label" :class="{offline:!store.connected}">{{ store.connected ? 'LIVE' : '连接中' }}</span></header>
      <div class="rail-kpis"><div><span>累计产量</span><b>{{ store.lineMetrics(store.selectedLine).output.toLocaleString() }}<small>件</small></b></div><div><span>设备综合效率</span><b>{{ store.oeeRate }}<small>%</small></b></div><div><span>输送速度</span><b>{{ store.lineMetrics(store.selectedLine).speed }}<small>m/s</small></b></div><div><span>一次检验合格率</span><b>{{ store.passRate ?? '—' }}<small>%</small></b></div></div>
      <template v-if="!compact">
        <div class="rail-section"><div class="section-label"><span>生产控制</span><b>{{ {AUTO:'自动',MANUAL:'手动',MAINTENANCE:'检修'}[mode] || mode }}</b></div><div class="rail-controls"><button class="btn primary" :disabled="!!pending||!store.connected||mode!=='AUTO'||['RUNNING','FAULT','INTERLOCK','OFFLINE'].includes(lineStatus)" @click="control('START')"><Play/>启动产线</button><button class="btn" :disabled="!!pending||!store.connected||!['RUNNING','FAULT','INTERLOCK'].includes(lineStatus)" @click="control('STOP')"><Pause/>停止</button></div><p v-if="feedback||ackText" class="command-response" role="status">{{ feedback || ackText }}</p><RouterLink class="rail-link" to="/lines">完整控制与故障诊断 <ArrowUpRight/></RouterLink></div>
        <div v-if="device" class="rail-section"><div class="section-label"><span>{{ device.deviceName }}</span><span :class="['status',device.status]">{{ statusLabel(device.status) }}</span></div><div v-if="metrics.length" class="selected-metrics"><div v-for="([key,value]) in metrics" :key="key"><span>{{ metricName(key) }}</span><b>{{ format(value) }} <small>{{ metricUnit(key,device.deviceType) }}</small></b></div></div><p v-else class="rail-note">等待该设备动态遥测</p><p v-if="!selectedHasModel" class="rail-note">此设备尚未配置模型对应关系，当前显示实时数据。</p><RouterLink class="rail-link" :to="{path:'/devices',query:{device:selected}}">查看设备历史趋势 <ArrowUpRight/></RouterLink></div>
      </template>
      <div class="rail-section equipment-section"><div class="section-label"><span>工序设备</span><b>{{ store.lineDevices.length }} 台</b></div><div class="equipment-list"><button v-for="item in store.lineDevices" :key="item.deviceCode" :class="{selected:selected===item.deviceCode}" @click="choose(item.deviceCode)"><i :class="item.status"></i><span>{{ item.deviceName }}<small>{{ item.deviceCode }}</small></span><b>{{ mappedCodes.includes(item.deviceCode) ? (processModels[item.deviceCode]?.region ? '工序区域' : '定位') : '数据' }}</b></button><p v-if="!store.lineDevices.length" class="rail-note">等待设备遥测接入</p></div></div>
      <footer><i></i> 模型动画由设备实时状态驱动</footer>
    </aside>
  </section>
</template>

<style scoped>
.workstation{display:grid;grid-template-columns:minmax(0,1fr) 300px;min-height:620px;border:1px solid var(--line);border-radius:12px;overflow:hidden;background:#0c1724}.workstation.compact{min-height:470px;grid-template-columns:minmax(0,1fr) 260px}.digital-stage{position:relative;min-width:0;isolation:isolate}.digital-stage::after{content:"";position:absolute;inset:0;pointer-events:none;box-shadow:inset 0 0 100px #050c1566;z-index:0}.digital-stage :deep(.three-host){position:absolute;inset:0}.stage-caption{position:absolute;left:24px;top:24px;pointer-events:none;text-shadow:0 2px 14px #000}.stage-caption h2{font-size:20px;letter-spacing:.7px;margin:9px 0;color:#f0f8fc}.stage-caption p{font-size:12px;color:#9cafc2;margin:0}.stage-top-actions{position:absolute;right:18px;top:20px;display:flex;align-items:center;gap:10px}.stage-icon{width:32px;height:32px;display:grid;place-items:center;background:#0a1726c9;border:1px solid #3c5266;border-radius:6px;color:#c2d6e6;cursor:pointer}.stage-icon svg{width:16px}.camera-dock{position:absolute;bottom:26px;left:50%;transform:translateX(-50%);display:flex;align-items:center;gap:3px;padding:5px;border:1px solid #3c5266;border-radius:9px;background:#0b1728e8;backdrop-filter:blur(12px);white-space:nowrap;box-shadow:0 8px 30px #0004}.camera-dock>span{display:flex;align-items:center;gap:5px;color:#8fa4b9;font-size:11px;padding:0 10px}.camera-dock svg{width:14px;height:14px}.camera-dock button{height:31px;padding:0 14px;border:0;border-radius:5px;background:transparent;color:#a3b5c9;cursor:pointer;font-size:12px}.camera-dock button.active{background:#249bbd;color:#fff}.camera-dock button:hover{background:#274055;color:#fff}.camera-dock a{display:flex;align-items:center;gap:5px;color:#7dddff;text-decoration:none;border-left:1px solid #354b60;padding:0 10px;margin-left:3px;font-size:12px}.camera-dock .reset-view{padding:0 9px}.orbit-hint{position:absolute;bottom:7px;left:50%;transform:translateX(-50%);font-size:10px;color:#8297ad;white-space:nowrap}.asset-caption{position:absolute;left:22px;bottom:90px;display:flex;gap:10px;align-items:center;padding:12px;background:#0a1729e6;border:1px solid #3a728c;border-left:3px solid var(--teal);border-radius:6px;max-width:calc(100% - 44px)}.asset-caption>svg{width:20px;color:var(--teal);flex-shrink:0}.asset-caption b,.asset-caption small{display:block}.asset-caption b{font-size:13px}.asset-caption small{font-size:11px;color:var(--muted);margin-top:4px}.asset-caption button{border:0;background:transparent;color:var(--muted);font-size:20px;cursor:pointer}.workstation-rail{position:relative;background:#0d1928;border-left:1px solid var(--line);display:flex;flex-direction:column;min-height:0;max-height:780px;overflow:auto}.workstation-rail>header{position:relative;padding:22px 18px 17px;border-bottom:1px solid var(--line)}.workstation-rail h3{font-size:15px;margin:6px 0 0}.workstation-rail .eyebrow{font-size:8px;letter-spacing:1.5px}.live-label{position:absolute;right:18px;top:24px;border:1px solid #245847;padding:3px 6px;color:#5ce1ae;font:9px Consolas;letter-spacing:1px;border-radius:3px}.live-label.offline{color:var(--amber);border-color:#67522f}.rail-kpis{display:grid;grid-template-columns:1fr 1fr;border-bottom:1px solid var(--line);padding:7px 12px}.rail-kpis>div{padding:13px 7px}.rail-kpis span{font-size:11px;color:var(--muted);display:block}.rail-kpis b{display:block;font:600 26px 'Bahnschrift',Consolas,sans-serif;color:#e6f3fb;margin-top:6px;font-variant-numeric:tabular-nums}.rail-kpis small{font-size:10px;font-weight:400;color:#8b9fb4;margin-left:5px}.rail-section{padding:16px 18px;border-bottom:1px solid var(--line)}.section-label{display:flex;justify-content:space-between;gap:6px;align-items:center;font-size:12px;margin-bottom:13px;color:#d1e0ed}.section-label>b{font-weight:400;font-size:11px;color:var(--muted)}.rail-controls{display:flex;gap:8px}.rail-controls .btn{flex:1;padding:0 8px;font-size:12px}.rail-controls svg{width:14px}.rail-link{display:flex;align-items:center;gap:6px;color:#79c7e5;font-size:11px;text-decoration:none;margin-top:14px}.rail-link svg{width:13px}.command-response{font-size:11px;color:var(--amber);line-height:1.7;margin-bottom:0}.selected-metrics>div{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:9px 0;border-bottom:1px solid #203044;font-size:12px}.selected-metrics span{color:var(--muted)}.selected-metrics small{font-size:10px;color:var(--muted)}.equipment-section{flex:1}.equipment-list{max-height:290px;overflow:auto}.compact .equipment-list{max-height:160px}.equipment-list button{display:grid;grid-template-columns:6px 1fr auto;gap:10px;align-items:center;width:100%;border:1px solid transparent;border-radius:6px;color:#bdcfdf;background:transparent;padding:9px 7px;text-align:left;cursor:pointer}.equipment-list button:hover,.equipment-list button.selected{border-color:#305c74;background:#142e40}.equipment-list span{font-size:12px}.equipment-list small{display:block;font:9px Consolas;color:#778fa5;margin-top:4px}.equipment-list b{color:#7295ac;font-size:10px;font-weight:400}.equipment-list i{width:6px;height:6px;border-radius:50%;background:#5c6e80}.equipment-list i.RUNNING{background:var(--green)}.equipment-list i.STOPPED{background:var(--amber)}.equipment-list i.FAULT,.equipment-list i.INTERLOCK{background:var(--red)}.rail-note{font-size:11px;line-height:1.7;color:var(--muted)}.workstation-rail>footer{padding:14px 18px;font-size:10px;color:#728aa2;display:flex;align-items:center;gap:7px}.workstation-rail>footer i{width:4px;height:4px;border-radius:50%;background:var(--teal)}.workstation:fullscreen{height:100vh;border:0;border-radius:0}.workstation:fullscreen .workstation-rail{max-height:100vh}@media(min-width:1400px){.workstation:not(.compact){min-height:calc(100vh - 260px)}}@media(max-width:1100px){.workstation.compact{grid-template-columns:minmax(0,1fr) 230px}.stage-caption h2{font-size:17px}.stage-caption{left:18px;top:20px}.stage-caption p{font-size:10px}}@media(max-width:850px){.workstation,.workstation.compact{grid-template-columns:1fr}.digital-stage{min-height:440px}.workstation-rail{border-left:0;border-top:1px solid var(--line);max-height:none}.compact .equipment-section,.compact .workstation-rail>footer{display:none}.rail-kpis{grid-template-columns:repeat(4,1fr)}.compact .workstation-rail>header{display:none}.workstation-rail>header{padding:16px 18px}.rail-kpis b{font-size:22px}.camera-dock a{font-size:11px}}@media(max-width:480px){.digital-stage{min-height:410px}.stage-top-actions{top:83px;left:18px;right:auto}.camera-dock button{padding:0 10px}.camera-dock>span{display:none}.rail-kpis{grid-template-columns:1fr 1fr}.stage-caption h2{font-size:17px}}
</style>
