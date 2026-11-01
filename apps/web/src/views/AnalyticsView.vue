<script setup lang="ts">
import { computed, ref } from 'vue'
import { Download } from '@lucide/vue'
import EChart from '../components/EChart.vue'
import { lines, useFactoryStore } from '../stores/factory'

type RangeKey = 'today' | 'week' | 'month'
const store = useFactoryStore()
const range = ref<RangeKey>('today')
const common = { textStyle: { fontFamily: 'Segoe UI, Microsoft YaHei' }, grid: { left: 48, right: 24, top: 35, bottom: 42 } }
const rangeConfig: Record<RangeKey, { labels: string[]; title: string; weights: number[] }> = {
  today: { labels: ['08:00', '10:00', '12:00', '14:00', '16:00', '18:00'], title: '今日分时产量', weights: [.08, .13, .16, .19, .21, .23] },
  week: { labels: ['周一', '周二', '周三', '周四', '周五', '周六', '周日'], title: '本周每日产量', weights: [.13, .14, .14, .15, .14, .15, .15] },
  month: { labels: ['第1周', '第2周', '第3周', '第4周'], title: '本月周产量', weights: [.23, .25, .26, .26] },
}
const output = computed(() => lines.reduce((sum, line) => sum + Number(store.lineMetrics(line.code).output), 0))
const rangeData = computed(() => {
  const config = rangeConfig[range.value]
  const weights = config.weights
  return config.labels.map((_label, index) => Math.round(output.value * weights[index]))
})
const outputOption = computed(() => ({
  __height: 340,
  ...common,
  grid: { left: 52, right: 24, top: 34, bottom: 82 },
  tooltip: { trigger: 'axis', backgroundColor: '#0c1a28', borderColor: '#2a526a', textStyle: { color: '#dcebf3' }, axisPointer: { type: 'shadow' }, valueFormatter: (value: any) => `${value ?? 0} 件` },
  legend: { left: 'center', bottom: 14, itemWidth: 18, itemHeight: 9, itemGap: 24, textStyle: { fontSize: 10, color: '#829bad' } },
  xAxis: { type: 'category', data: rangeConfig[range.value].labels, axisLabel: { color: '#7694a9', margin: 13 }, axisTick: { show: false }, axisLine: { lineStyle: { color: '#29445a' } } },
  yAxis: { type: 'value', splitLine: { lineStyle: { color: '#182d40' } }, axisLabel: { color: '#7694a9' } },
  series: lines.map(line => ({ name: line.name, type: 'bar', barWidth: lines.length === 1 ? 24 : 14, barGap: '25%', barCategoryGap: '48%', data: rangeData.value, itemStyle: { color: '#27d7c7', borderRadius: [2, 2, 0, 0] } })),
}))
const qualityRate = computed(() => store.passRate ?? 0)
const qualityOption = computed(() => {
  const total = 1000
  const pass = Math.round(total * qualityRate.value / 100)
  const defects = total - pass
  const sizeDefect = Math.round(defects * .6)
  return {
    tooltip: { trigger: 'item', backgroundColor: '#0c1a28', borderColor: '#2a526a', textStyle: { color: '#dcebf3' }, formatter: '{b}: {c} 件 ({d}%)' },
    legend: { bottom: 8, textStyle: { fontSize: 10, color: '#829bad' } },
    series: [{ type: 'pie', radius: ['48%', '70%'], center: ['50%', '45%'], label: { show: false }, data: [{ value: pass, name: '合格品', itemStyle: { color: '#38d69f' } }, { value: sizeDefect, name: '尺寸异常', itemStyle: { color: '#f0b957' } }, { value: defects - sizeDefect, name: '外观异常', itemStyle: { color: '#ff6677' } }] }],
  }
})
const oeeValues = computed(() => [store.availabilityRate, store.performanceRate ?? 0, qualityRate.value, store.healthScore, store.planAchievement])
const oeeOption = computed(() => ({
  ...common,
  tooltip: { trigger: 'axis', backgroundColor: '#0c1a28', borderColor: '#2a526a', textStyle: { color: '#dcebf3' } },
  radar: { indicator: [{ name: '时间开动率', max: 100 }, { name: '性能开动率', max: 100 }, { name: '质量指数', max: 100 }, { name: '设备健康', max: 100 }, { name: '计划达成', max: 100 }], radius: '64%', axisName: { color: '#829bad', fontSize: 10 }, splitLine: { lineStyle: { color: '#29445a' } }, splitArea: { areaStyle: { color: ['#0c1927', '#101f30'] } } },
  series: [{ type: 'radar', data: [{ value: oeeValues.value, name: '本期', areaStyle: { color: '#27d7c733' }, lineStyle: { color: '#27d7c7' }, itemStyle: { color: '#27d7c7' } }, { value: oeeValues.value.map(value => Math.max(0, Number((value - 5).toFixed(1)))), name: '上期', lineStyle: { color: '#627f94' }, itemStyle: { color: '#627f94' } }] }],
  legend: { bottom: 5, textStyle: { color: '#829bad' } },
}))
const segmentRows = computed(() => [
  { name: '压印成型段', product: '上料 · 压印 · 质检', score: store.segmentScore('LINE_001'), color: '#0f8989' },
  { name: '分拣包装段', product: '称重 · 分拣 · 包装', score: store.segmentScore('LINE_002'), color: '#3d7bd9' },
])
const qualityText = computed(() => store.passRate == null ? '--' : store.passRate.toFixed(2))
function exportReport() {
  const rows = ['统计周期,生产线,产品,计划产量,实际产量,达成率,在线率,OEE,合格率', ...lines.map(line => {
    const actual = store.lineMetrics(line.code).output
    return `${rangeConfig[range.value].title},${line.name},${line.product},${line.capacity},${actual},${Math.round(Number(actual) / line.capacity * 100)}%,${store.onlineRate}%,${store.oeeRate}%,${qualityText.value}%`
  })]
  const blob = new Blob(['\uFEFF' + rows.join('\n')], { type: 'text/csv;charset=utf-8' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = '生产统计报表.csv'
  link.click()
  URL.revokeObjectURL(link.href)
}
</script>
<template>
  <div class="page">
    <div class="page-head"><div><h1>统计分析</h1><p>产量、效率、质量与设备运行绩效综合分析</p></div><div class="control-row"><div class="segmented"><button :class="{active:range==='today'}" @click="range='today'">今日</button><button :class="{active:range==='week'}" @click="range='week'">本周</button><button :class="{active:range==='month'}" @click="range='month'">本月</button></div><button class="btn" @click="exportReport"><Download/>导出报表</button></div></div>
    <section class="analysis-grid">
      <div class="panel wide"><div class="panel-head"><div><span class="eyebrow">PRODUCTION</span><h2>{{ rangeConfig[range].title }}</h2></div><span>单位：件</span></div><EChart :option="outputOption"/></div>
      <div class="panel"><div class="panel-head"><div><span class="eyebrow">QUALITY</span><h2>质量构成</h2></div><span>合格率 {{ qualityText }}%</span></div><EChart :option="qualityOption"/></div>
      <div class="panel"><div class="panel-head"><div><span class="eyebrow">OEE ANALYSIS</span><h2>综合效率分析</h2></div><span>本期 / 上期</span></div><EChart :option="oeeOption"/></div>
      <div class="panel wide"><div class="panel-head"><div><span class="eyebrow">LINE RANKING</span><h2>工段绩效</h2></div><span>按设备健康度</span></div><div class="rank"><div v-for="(segment,index) in segmentRows" :key="segment.name"><b>{{ index+1 }}</b><span>{{ segment.name }}<small>{{ segment.product }}</small></span><div><i :style="{width:segment.score+'%',background:segment.color}"></i></div><strong>{{ segment.score }}%</strong></div></div></div>
    </section>
  </div>
</template>
<style scoped>
.control-row .btn svg{width:15px}.analysis-grid{display:grid;grid-template-columns:1.45fr 1fr;gap:16px;min-width:0}.analysis-grid>.panel{min-width:0;overflow:hidden}.wide{min-width:0}.rank{padding:23px}.rank>div{height:68px;display:grid;grid-template-columns:30px 150px 1fr 52px;align-items:center;gap:13px;border-bottom:1px solid #1a2e40}.rank>div>b{width:26px;height:26px;border:1px solid #2b4b62;display:grid;place-items:center;background:#0b1826;color:var(--teal);font:600 11px Consolas}.rank span{font-size:11px;color:#c9dce8}.rank span small{display:block;color:var(--muted);font-size:9px;margin-top:5px}.rank div>div{height:6px;background:#08131f;border:1px solid #1a3043}.rank i{display:block;height:100%;box-shadow:0 0 10px rgba(39,215,199,.22)}.rank strong{text-align:right;font:600 13px Consolas;color:#d9eaf3}@media(max-width:950px){.analysis-grid{grid-template-columns:1fr}.rank>div{grid-template-columns:30px 110px 1fr 42px}}@media(max-width:480px){.panel-head{padding-inline:13px}.rank{padding:14px}.rank>div{grid-template-columns:24px 88px minmax(50px,1fr) 35px;gap:7px}}
</style>
