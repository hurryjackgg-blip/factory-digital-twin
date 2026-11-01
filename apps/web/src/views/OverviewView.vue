<script setup lang="ts">
import { computed } from 'vue'
import { ArrowUpRight, Boxes, Factory, Gauge, ShieldCheck } from '@lucide/vue'
import EChart from '../components/EChart.vue'
import { lines, statusLabel, useFactoryStore } from '../stores/factory'

const store = useFactoryStore()
const output = computed(() => lines.reduce((sum, line) => sum + Number(store.lineMetrics(line.code).output), 0))
const running = computed(() => lines.filter(line => store.lineStatus(line.code) === 'RUNNING').length)
const flowLabels = ['08:00', '10:00', '12:00', '14:00', '16:00', '18:00']
const outputOption = computed(() => {
  const now = new Date()
  const endHour = Math.max(8, Math.min(18, now.getHours() + now.getMinutes() / 60))
  const data = flowLabels.map((_label, index) => {
    const hour = 8 + index * 2
    if (hour > endHour) return null
    return Math.round(output.value * (endHour <= 8 ? 1 : Math.min(1, (hour - 8) / (endHour - 8))))
  })
  return {
    grid: { left: 42, right: 18, top: 28, bottom: 32 },
    tooltip: { trigger: 'axis', valueFormatter: (value: any) => `${value ?? 0} 件` },
    legend: { right: 10, top: 0, textStyle: { fontSize: 10, color: '#6b7b84' } },
    xAxis: { type: 'category', data: flowLabels, axisLine: { lineStyle: { color: '#dce4e7' } }, axisLabel: { color: '#76868e' } },
    yAxis: { type: 'value', axisLabel: { color: '#76868e' }, splitLine: { lineStyle: { color: '#edf1f3' } } },
    series: lines.map(line => ({ name: line.name, type: 'line', smooth: true, symbol: 'circle', symbolSize: 5, data, lineStyle: { width: 2, color: line.color }, itemStyle: { color: line.color }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: line.color + '35' }, { offset: 1, color: line.color + '00' }] } } }))
  }
})
const utilization = computed(() => ({
  tooltip: { trigger: 'item' },
  series: [{ type: 'gauge', startAngle: 210, endAngle: -30, min: 0, max: 100, splitNumber: 5, radius: '92%', axisLine: { lineStyle: { width: 13, color: [[.72, '#1ba6a6'], [1, '#e7edef']] } }, pointer: { itemStyle: { color: '#17242d' }, width: 4, length: '57%' }, axisTick: { show: false }, splitLine: { length: 8, lineStyle: { color: '#93a3aa' } }, axisLabel: { distance: 18, color: '#7a8990', fontSize: 9 }, detail: { valueAnimation: true, formatter: '{value}%', fontSize: 22, offsetCenter: [0, '55%'], color: '#17242d' }, data: [{ value: store.oeeRate }] }]
}))
const passRateText = computed(() => store.passRate == null ? '--' : store.passRate.toFixed(2))
const lineStatusClass = computed(() => store.lineStatus(lines[0].code))
</script>
<template>
  <div class="page">
    <div class="page-head"><div><h1>生产运营总览</h1><p>压印分拣包装一体化产线实时运行状态与关键生产指标</p></div><span :class="['status', lineStatusClass]">数据更新于 {{ new Date().toLocaleTimeString('zh-CN',{hour12:false}) }}</span></div>
    <section class="metric-grid">
      <div class="metric-card"><div><span class="label">今日累计产量</span><strong>{{ output.toLocaleString() }} <small>件</small></strong><span class="sub">实时累计</span></div><span class="metric-icon"><Boxes/></span></div>
      <div class="metric-card"><div><span class="label">运行生产线</span><strong>{{ running }} / {{ lines.length }} <small>条</small></strong><span class="sub">整体设备在线率 {{ store.onlineRate }}%</span></div><span class="metric-icon blue"><Factory/></span></div>
      <div class="metric-card"><div><span class="label">设备综合效率 OEE</span><strong>{{ store.oeeRate }} <small>%</small></strong><span class="sub">实时估算</span></div><span class="metric-icon amber"><Gauge/></span></div>
      <div class="metric-card"><div><span class="label">一次检验合格率</span><strong>{{ passRateText }} <small>%</small></strong><span class="sub">目标值 ≥ 98.5%</span></div><span class="metric-icon"><ShieldCheck/></span></div>
    </section>
    <section class="split">
      <div class="panel"><div class="panel-head"><div><span class="eyebrow">OUTPUT TREND</span><h2>今日分时产量趋势</h2></div><span>单位：件</span></div><EChart :option="outputOption"/></div>
      <div class="panel"><div class="panel-head"><div><span class="eyebrow">OEE</span><h2>设备综合效率</h2></div><span>实时估算</span></div><EChart :option="utilization"/></div>
    </section>
    <section class="line-overview"><article v-for="line in lines" :key="line.code" class="panel line-card"><header><div><span class="mono">{{ line.displayCode }}</span><h3>{{ line.name }}</h3><p>{{ line.product }} · {{ line.shift }}</p></div><span :class="['status',store.lineStatus(line.code)]">{{ statusLabel(store.lineStatus(line.code)) }}</span></header><div class="line-progress"><i :style="{width:Math.min(100,Number(store.lineMetrics(line.code).output)/line.capacity*100)+'%',background:line.color}"></i></div><footer><div><span>计划产量</span><b>{{ line.capacity }}</b></div><div><span>实际产量</span><b>{{ store.lineMetrics(line.code).output }}</b></div><div><span>达成率</span><b>{{ Math.min(100,Math.round(Number(store.lineMetrics(line.code).output)/line.capacity*100)) }}%</b></div></footer></article></section>
    <section class="split bottom"><div class="panel"><div class="panel-head"><h2>实时生产事件</h2><span>最近状态变化</span></div><div class="events"><div v-for="event in store.events" :key="event.id"><time>{{ event.time }}</time><i :class="event.type"></i><span>{{ event.text }}</span></div><div v-if="!store.events.length" class="empty"><span><b>暂无状态变化</b>设备正在稳定运行</span></div></div></div><div class="panel"><div class="panel-head"><h2>待处理事项</h2><span>{{ store.alarms.length }} 项</span></div><div v-if="!store.alarms.length" class="empty"><span><b>生产运行正常</b>当前没有待处理告警</span></div><div v-for="alarm in store.alarms.slice(0,4)" :key="alarm.id" class="todo"><span>{{ alarm.level }}</span><div><b>{{ alarm.title }}</b><p>{{ alarm.deviceCode }} · {{ alarm.message }}</p></div></div></div></section>
  </div>
</template>
<style scoped>
.trend,.sub{display:flex;align-items:center;gap:3px;font-size:10px;margin-top:8px;color:#788991}.trend{color:var(--green)}.trend svg{width:12px}.blue{background:#eef3fb;color:var(--blue)}.amber{background:#fbf3e5;color:var(--amber)}.line-overview{display:grid;grid-template-columns:minmax(0,1fr);gap:14px;margin-top:14px}.line-card{padding:17px}.line-card header{display:flex;justify-content:space-between}.line-card h3{font-size:14px;margin:5px 0}.line-card p{font-size:10px;color:var(--muted);margin:0}.line-progress{height:5px;background:#e8edef;margin:20px 0}.line-progress i{display:block;height:100%}.line-card footer{display:grid;grid-template-columns:repeat(3,1fr)}.line-card footer div{border-right:1px solid var(--line);text-align:center}.line-card footer div:last-child{border:0}.line-card footer span,.line-card footer b{display:block}.line-card footer span{font-size:9px;color:var(--muted)}.line-card footer b{font-size:14px;margin-top:5px}.bottom{grid-template-columns:1.2fr .8fr}.events{padding:10px 18px}.events>div{height:38px;display:flex;align-items:center;border-bottom:1px solid #edf1f3;font-size:11px}.events time{color:#819099;width:72px}.events i{width:7px;height:7px;border-radius:50%;margin-right:11px;background:#98a7ae}.events i.RUNNING{background:var(--green)}.events i.STOPPED{background:var(--amber)}.events i.MAINTENANCE{background:var(--blue)}.events i.FAULT,.events i.ALARM,.events i.INTERLOCK{background:var(--red)}.todo{padding:12px 16px;display:flex;gap:12px;border-bottom:1px solid #edf1f3}.todo>span{font-size:9px;color:var(--red);font-weight:700}.todo b{font-size:12px}.todo p{font-size:10px;color:var(--muted);margin:4px 0 0}@media(max-width:1050px){.line-overview{grid-template-columns:1fr}.bottom{grid-template-columns:1fr}}@media(max-width:680px){.line-card footer b{font-size:12px}}
</style>
