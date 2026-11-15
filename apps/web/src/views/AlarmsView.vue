<script setup lang="ts">
import { CheckCircle2, ShieldCheck, TriangleAlert } from '@lucide/vue'
import { useFactoryStore } from '../stores/factory'
const store=useFactoryStore()
</script>
<template><div class="page"><div class="page-head"><div><h1>告警中心</h1><p>设备异常、质量阈值及生产故障集中处置</p></div><button class="btn" @click="store.refreshAlarms"><ShieldCheck/>刷新告警</button></div><section class="alarm-kpis"><div><TriangleAlert/><span><b>{{ store.alarms.length }}</b>当前活动告警</span></div><div><CheckCircle2/><span><b>{{ store.alarms.filter(a=>a.level==='CRITICAL').length }}</b>严重告警</span></div><div><ShieldCheck/><span><b>{{ store.alarms.length?Math.max(72,98-store.alarms.length*3):100 }}%</b>设备健康指数</span></div></section><section class="panel alarm-panel"><div class="panel-head"><h2>待处理告警</h2><span>确认前请先排除实际故障原因</span></div><div v-if="!store.alarms.length" class="healthy"><ShieldCheck/><b>所有设备运行正常</b><p>当前没有未处理的设备告警</p></div><article v-for="alarm in store.alarms" :key="alarm.id" class="alarm-item"><span :class="['level',alarm.level]">{{ alarm.level }}</span><div><h3>{{ alarm.title }}</h3><p>{{ alarm.message }}</p><small>{{ alarm.deviceCode }} · {{ alarm.createdAt?.replace('T',' ') }}</small></div><button class="btn" @click="store.resolveAlarm(alarm.id)"><CheckCircle2/>确认处理</button></article></section></div></template>
<style scoped>.alarm-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:14px}.alarm-kpis>div{height:86px;padding:18px;background:#fff;border:1px solid var(--line);display:flex;align-items:center;gap:15px}.alarm-kpis svg{width:30px;color:var(--teal)}.alarm-kpis span,.alarm-kpis b{display:block}.alarm-kpis span{font-size:10px;color:var(--muted)}.alarm-kpis b{font-size:22px;color:var(--ink);margin-bottom:4px}.alarm-item{min-height:94px;padding:16px 18px;border-bottom:1px solid #e8edef;display:grid;grid-template-columns:72px 1fr auto;align-items:center;gap:15px}.level{font-size:9px;font-weight:750;color:var(--amber)}.level.CRITICAL{color:var(--red)}.alarm-item h3{font-size:13px;margin:0}.alarm-item p{font-size:11px;color:#4d6069;margin:6px 0}.alarm-item small{font-size:9px;color:#87959b}.alarm-item .btn svg{width:15px}.healthy{min-height:300px;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#819097}.healthy svg{width:45px;color:var(--green);margin-bottom:13px}.healthy b{color:var(--ink)}.healthy p{font-size:11px}@media(max-width:680px){.alarm-kpis{grid-template-columns:1fr}.alarm-item{grid-template-columns:55px 1fr}.alarm-item .btn{grid-column:2;justify-self:start}}</style>

<style scoped>
/* —— v2 视觉：告警指标与处置列表 —— */
.alarm-kpis{gap:16px;margin-bottom:16px}
.alarm-kpis>div{height:104px;padding:20px 22px;gap:16px;border:1px solid var(--panel-border);border-radius:var(--radius-xl);background:var(--panel-fill);box-shadow:var(--shadow-sm);backdrop-filter:blur(var(--blur)) saturate(1.15);-webkit-backdrop-filter:blur(var(--blur)) saturate(1.15)}
.alarm-kpis svg{width:46px;height:46px;padding:11px;border-radius:14px;background:linear-gradient(150deg,rgba(11,139,140,.14),rgba(11,139,140,.05));color:var(--teal)}
.alarm-kpis span{font-size:10.5px;letter-spacing:.02em}
.alarm-kpis b{font-size:27px;letter-spacing:-.02em;margin-bottom:5px;font-variant-numeric:tabular-nums}
.alarm-panel{border-radius:var(--radius-xl);overflow:hidden}
.alarm-item{min-height:100px;padding:18px 22px;grid-template-columns:78px 1fr auto;gap:18px;border-bottom:1px solid rgba(12,48,56,.06)}
.level{font-size:9px;font-weight:700;letter-spacing:.09em;padding:4px 8px;border-radius:var(--pill);background:rgba(189,124,22,.13);text-align:center}
.level.CRITICAL{background:rgba(205,66,80,.13)}
.alarm-item h3{font-size:14px}
.alarm-item p{font-size:11.5px;line-height:1.6;margin:7px 0}
.alarm-item small{font-size:9.5px;font-family:var(--font-mono)}
.healthy{min-height:340px}
</style>
