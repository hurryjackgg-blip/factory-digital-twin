<script setup lang="ts">
import { computed, ref } from 'vue'
import { Download, RefreshCw } from '@lucide/vue'
import EChart from '../components/EChart.vue'
import { useFactoryStore } from '../stores/factory'
import { minuteProduction, useProductionHistory } from '../services/productionHistory'

const store=useFactoryStore(),history=useProductionHistory(),range=ref<'today'|'week'|'month'>('today')
const points=computed(()=>{
  const start=new Date();start.setHours(0,0,0,0)
  if(range.value==='week')start.setDate(start.getDate()-((start.getDay()+6)%7))
  if(range.value==='month')start.setDate(1)
  return history.points.value.filter(point=>point.time>=start.getTime())
})
const bins=computed(()=>minuteProduction(points.value))
const covered=computed(()=>points.value.length>1?`${new Date(points.value[0].time).toLocaleString('zh-CN',{hour12:false})} — ${new Date(points.value[points.value.length-1].time).toLocaleTimeString('zh-CN',{hour12:false})}`:'暂无连续采样')
const outputOption = computed(() => ({
  __height: 300,
  grid: { left: 48, right: 24, top: 25, bottom: 40 },
  tooltip: {
    trigger: 'axis',
    valueFormatter: (value: unknown) => typeof value === 'number' && Number.isFinite(value) ? `${value} 件` : '无采样',
  },
  xAxis: { type: 'time', axisLabel: { color: '#8ca4b8' }, axisLine: { lineStyle: { color: '#294052' } }, splitLine: { show: false } },
  yAxis: { type: 'value', minInterval: 1, axisLabel: { color: '#8ca4b8' }, splitLine: { lineStyle: { color: '#223448', type: 'dashed' } } },
  series: [{
    type: 'line',
    name: '分钟内已观测增量',
    smooth: false,
    connectNulls: false,
    symbol: 'circle',
    symbolSize: 6,
    lineStyle: { width: 2.5, color: '#50cce9' },
    itemStyle: { color: '#50cce9' },
    data: bins.value.flatMap<[number, number | null]>(({ time, count }, index, minutes) => {
      const previous = minutes[index - 1]
      if (previous && time - previous.time > 60_000) return [[previous.time + 60_000, null], [time, count]]
      return [[time, count]]
    }),
  }],
}))
const efficiency=computed(()=>[
  {name:'时间开动率',value:store.availabilityRate,color:'#7aa6f8'},
  {name:'性能开动率',value:store.performanceRate,color:'#50cce9'},
  {name:'质量指数',value:store.passRate,color:'#5ad4a3'},
])
const qualityOption=computed(()=>({__height:270,tooltip:{trigger:'item',formatter:'{b}：{c}%'},title:{text:store.passRate==null?'—':`${store.passRate}%`,subtext:'当前合格率',left:'center',top:'36%',textStyle:{fontSize:28,fontFamily:'Bahnschrift',color:'#e5eef7'},subtextStyle:{fontSize:11,color:'#8ca4b8'}},series:[{type:'pie',radius:['64%','78%'],center:['50%','50%'],label:{show:false},emphasis:{scale:false},data:[{name:'合格比例',value:store.passRate??0,itemStyle:{color:'#5ad4a3'}},{name:'不合格比例',value:store.passRate==null?0:Number((100-store.passRate).toFixed(2)),itemStyle:{color:'#edbc6b'}}]}]}))
const increment=computed(()=>bins.value.reduce((sum,point)=>sum+point.count,0))
function exportReport(){
  const rows=[['采样时间','连续制造线出料累计计数'],...points.value.map(point=>[new Date(point.time).toLocaleString('zh-CN',{hour12:false}),point.count])]
  const blob=new Blob(['\uFEFF'+rows.map(row=>row.join(',')).join('\n')],{type:'text/csv;charset=utf-8'}),link=document.createElement('a')
  link.href=URL.createObjectURL(blob);link.download='产线实测数据.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
</script>
<template>
  <div class="page analytics-page"><div class="page-head"><div><span class="eyebrow">PRODUCTION STATISTICS</span><h1>统计分析</h1><p>展示出料采样统计、当前质量指标及设备综合效率估算</p></div><div class="control-row"><div class="segmented"><button v-for="item in (['today','week','month'] as const)" :key="item" :class="{active:range===item}" @click="range=item">{{{today:'今日',week:'本周',month:'本月'}[item]}}</button></div><button class="btn" :disabled="history.loading.value" @click="history.refresh"><RefreshCw class="icon"/>刷新</button><button class="btn" :disabled="!points.length" @click="exportReport"><Download class="icon"/>导出采样</button></div></div>
    <div class="coverage-note"><i></i><span>实际采样覆盖：{{covered}}</span><b>{{points.length}} 个采样点</b></div><p v-if="history.error.value" class="history-error" role="status">{{history.error.value}}</p>
    <section class="analysis-layout"><article class="panel production-chart"><div class="panel-head"><div><span class="eyebrow">MEASURED THROUGHPUT</span><h2>分钟产出 · 实测增量</h2></div><span>已观测产出 {{increment.toLocaleString()}} 件</span></div><EChart v-if="bins.length" :key="range" :option="outputOption" history/><div v-else class="empty"><span><b>{{history.loading.value?'正在读取历史数据':'暂无连续采样'}}</b>采样到达后显示实际分钟增量</span></div><p class="data-note">后端当前最多返回每台设备最近 500 条记录。周期筛选仅显示其中已采集部分，断线、重置及未覆盖时段不补造数据，当前分钟可能尚未采完。</p></article><article class="panel"><div class="panel-head"><div><span class="eyebrow">QUALITY MONITOR</span><h2>当前质量表现</h2></div><span>设备实时遥测</span></div><EChart v-if="store.passRate!=null" :option="qualityOption"/><div v-else class="empty"><span><b>等待质检数据</b>接入后展示真实合格率</span></div><p class="data-note">仅展示质检机上报比例，不推算缺陷类型与合格品数量。</p></article><article class="panel"><div class="panel-head"><div><span class="eyebrow">OEE BREAKDOWN</span><h2>设备综合效率拆解</h2></div><span>当前估算</span></div><div class="efficiency-total"><b>{{store.oeeRate}}<small>%</small></b><span>开动率 × 性能 × 质量</span></div><div class="efficiency-bars"><div v-for="item in efficiency" :key="item.name"><span>{{item.name}}</span><b>{{item.value??'—'}}%</b><div><i :style="{width:(item.value??0)+'%',background:item.color}"></i></div></div></div><p class="data-note">开动率按运行设备比例估算；性能按输送速度估算，不等同于完整班次工时核算。</p></article><article class="panel"><div class="panel-head"><div><span class="eyebrow">SEGMENT HEALTH</span><h2>工段运行健康</h2></div><span>实时状态综合评分</span></div><div class="segment-list"><div v-for="(name,index) in ['取料与输送段','加工与复核段']" :key="name"><span class="segment-index">0{{index+1}}</span><div><h3>{{name}}</h3><p>{{index?'视觉复核 · 下料 · 入库':'托盘上料 · 滚筒输送 · 铣削加工'}}</p><div class="segment-progress"><i :style="{width:store.segmentScore(index?'LINE_002':'LINE_001')+'%'}"></i></div></div><b>{{store.segmentScore(index?'LINE_002':'LINE_001')}}<small>/100</small></b></div></div><p class="data-note">按设备当前状态加权，用于快速发现需关注的工段。</p></article></section>
  </div>
</template>
<style scoped>
.coverage-note{padding:13px 16px;border:1px solid #2c4257;background:#112336;border-radius:7px;display:flex;align-items:center;gap:9px;color:#99b1c6;font-size:11px;margin-bottom:20px;flex-wrap:wrap}.coverage-note i{height:5px;width:5px;border-radius:50%;background:var(--teal)}.coverage-note b{margin-left:auto;font-weight:400;color:#76bed8}.analysis-layout{display:grid;grid-template-columns:1.4fr 1fr;gap:20px}.analysis-layout>.panel{min-width:0}.data-note{margin:0;padding:0 20px 20px;font-size:11px;color:#7b96ad;line-height:1.8}.history-error{color:var(--amber);font-size:12px}.efficiency-total{display:flex;align-items:center;gap:18px;padding:25px 24px 17px}.efficiency-total b{font:42px Bahnschrift,Consolas;color:#e9f6fc}.efficiency-total small{font-size:16px;color:var(--muted);margin-left:5px}.efficiency-total>span{color:var(--muted);font-size:11px}.efficiency-bars{padding:0 24px 22px;display:grid;gap:16px}.efficiency-bars>div{display:grid;grid-template-columns:1fr auto;gap:10px;align-items:center}.efficiency-bars span,.efficiency-bars b{font-size:11px}.efficiency-bars b{font-family:Consolas;color:#cce0ee}.efficiency-bars>div>div{grid-column:1/-1;background:#1c3044;height:5px;border-radius:4px;overflow:hidden}.efficiency-bars i{height:100%;display:block;border-radius:4px;transition:width .4s}.segment-list{padding:7px 22px}.segment-list>div{display:flex;align-items:center;gap:16px;padding:24px 0;border-bottom:1px solid var(--line)}.segment-index{font:12px Consolas;color:#7199b1}.segment-list>div>div{flex:1}.segment-list h3{font-size:13px;margin:0;font-weight:500}.segment-list p{font-size:11px;color:var(--muted);margin:6px 0 14px}.segment-progress{background:#1c3044;height:5px;border-radius:4px}.segment-progress i{height:100%;display:block;background:var(--teal);border-radius:4px;transition:width .4s}.segment-list b{font:24px Bahnschrift,Consolas}.segment-list small{font-size:11px;color:var(--muted);margin-left:3px}@media(max-width:1000px){.analysis-layout{grid-template-columns:1fr}.analytics-page .page-head{flex-wrap:wrap}.coverage-note{line-height:1.7}}
</style>
