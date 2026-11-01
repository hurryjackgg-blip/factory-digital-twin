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
    tooltip: { trigger: 'axis', backgroundColor: '#0c1a28', borderColor: '#2a526a', textStyle: { color: '#dcebf3' }, valueFormatter: (value: any) => `${value ?? 0} 件` },
    legend: { right: 10, top: 0, textStyle: { fontSize: 10, color: '#7e99ad' } },
    xAxis: { type: 'category', data: flowLabels, axisLine: { lineStyle: { color: '#29445a' } }, axisLabel: { color: '#7694a9' } },
    yAxis: { type: 'value', axisLabel: { color: '#7694a9' }, splitLine: { lineStyle: { color: '#182d40' } } },
    series: lines.map(line => ({ name: line.name, type: 'line', smooth: true, symbol: 'circle', symbolSize: 5, data, lineStyle: { width: 2, color: '#27d7c7' }, itemStyle: { color: '#27d7c7' }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: '#27d7c745' }, { offset: 1, color: '#27d7c700' }] } } }))
  }
})
const utilization = computed(() => ({
  tooltip: { trigger: 'item', backgroundColor: '#0c1a28', borderColor: '#2a526a', textStyle: { color: '#dcebf3' } },
  series: [{ type: 'gauge', startAngle: 210, endAngle: -30, min: 0, max: 100, splitNumber: 5, radius: '92%', axisLine: { lineStyle: { width: 13, color: [[.72, '#27d7c7'], [1, '#182d40']] } }, pointer: { itemStyle: { color: '#d7edf4' }, width: 4, length: '57%' }, axisTick: { show: false }, splitLine: { length: 8, lineStyle: { color: '#4d7088' } }, axisLabel: { distance: 18, color: '#6e8ea3', fontSize: 9 }, detail: { valueAnimation: true, formatter: '{value}%', fontSize: 22, offsetCenter: [0, '55%'], color: '#e6f4fa' }, data: [{ value: store.oeeRate }] }]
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
.sub{display:flex;align-items:center;gap:4px;font-size:9px;margin-top:13px;color:#66859a;letter-spacing:.4px}.sub::before{content:"";width:12px;height:1px;background:#365a72}.blue{background:rgba(87,149,255,.07);color:var(--blue);border-color:rgba(87,149,255,.25)}.amber{background:rgba(240,185,87,.07);color:var(--amber);border-color:rgba(240,185,87,.25)}.line-overview{display:grid;grid-template-columns:minmax(0,1fr);gap:16px;margin-top:16px}.line-card{padding:21px 23px;background:linear-gradient(100deg,rgba(18,36,54,.98),rgba(10,23,37,.98));overflow:hidden}.line-card::before{content:"PRODUCTION LINE";position:absolute;right:24px;bottom:15px;color:rgba(101,142,167,.055);font:700 30px Consolas;letter-spacing:3px;pointer-events:none}.line-card header{display:flex;justify-content:space-between;position:relative}.line-card h3{font-size:16px;margin:7px 0;color:#e4f0f7;letter-spacing:.5px}.line-card p{font-size:10px;color:var(--muted);margin:0}.line-progress{height:5px;background:#09131f;margin:22px 0;border:1px solid #1b3043}.line-progress i{display:block;height:100%;background:var(--teal)!important;box-shadow:0 0 12px rgba(39,215,199,.45)}.line-card footer{display:grid;grid-template-columns:repeat(3,1fr);position:relative}.line-card footer div{border-right:1px solid var(--line);text-align:center}.line-card footer div:last-child{border:0}.line-card footer span,.line-card footer b{display:block}.line-card footer span{font-size:9px;color:var(--muted);letter-spacing:.4px}.line-card footer b{font:600 17px Consolas;margin-top:7px;color:#dcecf5}.bottom{grid-template-columns:1.2fr .8fr}.events{padding:10px 20px}.events>div{min-height:42px;display:flex;align-items:center;border-bottom:1px solid #182b3d;font-size:11px;color:#a9c1d1}.events time{color:#587c94;width:76px;font-family:Consolas}.events i{width:6px;height:6px;border-radius:50%;margin-right:12px;background:#637b8e}.events i.RUNNING{background:var(--green);box-shadow:0 0 8px rgba(56,214,159,.5)}.events i.STOPPED{background:var(--amber)}.events i.MAINTENANCE{background:var(--blue)}.events i.FAULT,.events i.ALARM,.events i.INTERLOCK{background:var(--red)}.todo{padding:14px 18px;display:flex;gap:12px;border-bottom:1px solid #182b3d}.todo>span{font-size:9px;color:var(--red);font-weight:700}.todo b{font-size:12px}.todo p{font-size:10px;color:var(--muted);margin:4px 0 0}@media(max-width:1050px){.line-overview{grid-template-columns:1fr}.bottom{grid-template-columns:1fr}}@media(max-width:680px){.line-card footer b{font-size:14px}.line-card::before{display:none}}
</style>
