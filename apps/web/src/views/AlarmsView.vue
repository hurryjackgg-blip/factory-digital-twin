<script setup lang="ts">
import { computed, ref } from 'vue'
import { CheckCircle2, RefreshCw, ShieldCheck, TriangleAlert } from '@lucide/vue'
import { useFactoryStore } from '../stores/factory'

const store = useFactoryStore()
const refreshing = ref(false), resolving = ref<number | null>(null), feedback = ref('')
const criticalCount = computed(() => store.alarms.filter(alarm => alarm.level === 'CRITICAL').length)
const health = computed(() => store.healthScore)
function formatTime(value?: string) {
  if (!value) return '--'
  const date = new Date(value.replace(' ', 'T'))
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString('zh-CN', { hour12: false })
}
async function refresh() {
  refreshing.value = true
  feedback.value = ''
  try { await store.refreshAlarms(); feedback.value = '告警列表已刷新' } finally { refreshing.value = false }
}
async function resolve(id: number) {
  resolving.value = id
  feedback.value = ''
  try {
    await store.resolveAlarm(id)
    feedback.value = '告警已确认处理'
  } catch {
    feedback.value = '告警确认失败，请检查后端服务后重试'
  } finally {
    resolving.value = null
  }
}
</script>
<template>
  <div class="page">
    <div class="page-head"><div><h1>告警中心</h1><p>设备异常、质量阈值及生产故障集中处置</p></div><button class="btn" :disabled="refreshing" @click="refresh"><RefreshCw :class="{spinning:refreshing}"/>刷新告警</button></div>
    <section class="alarm-kpis"><div><TriangleAlert/><span><b>{{ store.alarms.length }}</b>当前活动告警</span></div><div><CheckCircle2/><span><b>{{ criticalCount }}</b>严重告警</span></div><div><ShieldCheck/><span><b>{{ health }}%</b>设备健康指数</span></div></section>
    <section class="panel alarm-panel"><div class="panel-head"><h2>待处理告警</h2><span>确认前请先排除实际故障原因</span></div><p v-if="feedback" class="feedback">{{ feedback }}</p><div v-if="!store.alarms.length" class="healthy"><ShieldCheck/><b>所有设备运行正常</b><p>当前没有未处理的设备告警</p></div><article v-for="alarm in store.alarms" :key="alarm.id" class="alarm-item"><span :class="['level',alarm.level]">{{ alarm.level }}</span><div><h3>{{ alarm.title }}</h3><p>{{ alarm.message }}</p><small>{{ alarm.deviceCode }} · {{ formatTime(alarm.createdAt) }}</small></div><button class="btn" :disabled="resolving===alarm.id" @click="resolve(alarm.id)"><span v-if="resolving===alarm.id" class="loading"></span><CheckCircle2 v-else/>{{ resolving===alarm.id?'处理中':'确认处理' }}</button></article></section>
  </div>
</template>
<style scoped>
.alarm-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:14px}.alarm-kpis>div{height:86px;padding:18px;background:#fff;border:1px solid var(--line);display:flex;align-items:center;gap:15px}.alarm-kpis svg{width:30px;color:var(--teal)}.alarm-kpis span,.alarm-kpis b{display:block}.alarm-kpis span{font-size:10px;color:var(--muted)}.alarm-kpis b{font-size:22px;color:var(--ink);margin-bottom:4px}.feedback{margin:0;padding:10px 18px;background:#f2f8f7;color:var(--teal);font-size:10px;border-bottom:1px solid var(--line)}.alarm-item{min-height:94px;padding:16px 18px;border-bottom:1px solid #e8edef;display:grid;grid-template-columns:72px 1fr auto;align-items:center;gap:15px}.level{font-size:9px;font-weight:750;color:var(--amber)}.level.CRITICAL{color:var(--red)}.alarm-item h3{font-size:13px;margin:0}.alarm-item p{font-size:11px;color:#4d6069;margin:6px 0}.alarm-item small{font-size:9px;color:#87959b}.alarm-item .btn svg{width:15px}.loading{display:inline-block;width:12px;height:12px;border:2px solid #9aa8ad44;border-top-color:var(--teal);border-radius:50%;animation:spin .7s linear infinite}.spinning{animation:spin .8s linear infinite}.healthy{min-height:300px;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#819097}.healthy svg{width:45px;color:var(--green);margin-bottom:13px}.healthy b{color:var(--ink)}.healthy p{font-size:11px}@keyframes spin{to{transform:rotate(360deg)}}@media(max-width:680px){.alarm-kpis{grid-template-columns:1fr}.alarm-item{grid-template-columns:55px 1fr}.alarm-item .btn{grid-column:2;justify-self:start}}
</style>
