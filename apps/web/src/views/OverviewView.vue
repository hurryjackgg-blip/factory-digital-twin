<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { Activity, ArrowUpRight, Boxes, Gauge, ShieldCheck } from '@lucide/vue'
import EChart from '../components/EChart.vue'
import { statusLabel, useFactoryStore } from '../stores/factory'
import { useProductionHistory } from '../services/productionHistory'
import { CONTINUOUS_PAGE_STAGES } from '../data/continuousFactory'
import { useTwinBridge } from '../composables/useTwinBridge'
import { theme } from '../composables/useTheme'

const store=useFactoryStore(), history=useProductionHistory()
const previewFrame = ref<HTMLIFrameElement>()
const previewLineStatus = computed(() => store.lineStatus(store.selectedLine))
useTwinBridge(previewFrame, computed(() => store.devices), computed(() => store.connected), previewLineStatus)
function sendPreviewTheme() {
  previewFrame.value?.contentWindow?.postMessage({ type: 'twin-theme', theme: theme.value }, location.origin)
}
watch(theme, sendPreviewTheme)
const output=computed(()=>Number(store.lineMetrics(store.selectedLine).output))
const metrics=computed(()=>[
  {label:'累计产量',value:output.value.toLocaleString(),unit:'件',note:'整线出料计数（模拟器）',icon:Boxes,color:'cyan'},
  {label:'设备综合效率',value:store.oeeRate,unit:'%',note:'开动率 × 性能 × 质量 · 估算',icon:Gauge,color:'blue'},
  {label:'一次检验合格率',value:store.passRate?.toFixed(2)??'—',unit:'%',note:'来自在线检测工位遥测',icon:ShieldCheck,color:'green'},
  {label:'设备在线率',value:store.onlineRate,unit:'%',note:`${store.devices.filter(item=>item.status!=='OFFLINE').length} / ${store.devices.length} 台设备在线`,icon:Activity,color:'violet'},
])
const stages=CONTINUOUS_PAGE_STAGES
const outputOption=computed(()=>({
  __height:230,grid:{left:55,right:20,top:22,bottom:34},
  tooltip:{trigger:'axis',valueFormatter:(value:any)=>`${Number(value).toLocaleString()} 件`},
  xAxis:{type:'time',axisLabel:{color:'#829cb1',fontSize:10},axisLine:{lineStyle:{color:'#294052'}},splitLine:{show:false}},
  yAxis:{type:'value',scale:true,axisLabel:{color:'#829cb1',fontSize:10},splitLine:{lineStyle:{color:'#223448',type:'dashed'}}},
  series:[{name:'出料累计计数',type:'line',showSymbol:false,connectNulls:false,smooth:false,data:history.points.value.flatMap((point,index)=>index&&point.time-history.points.value[index-1].time>8000?[[point.time-1,null],[point.time,point.count]]:[[point.time,point.count]]),lineStyle:{color:'#52cdeb',width:2},itemStyle:{color:'#52cdeb'},areaStyle:{color:{type:'linear',x:0,y:0,x2:0,y2:1,colorStops:[{offset:0,color:'#52cdeb30'},{offset:1,color:'#52cdeb00'}]}}}]
}))
const status=computed(()=>store.lineStatus(store.selectedLine))
const freshness=computed(()=>{
  const latest=Math.max(0,...store.devices.map(device=>Date.parse(device.timestamp)||0))
  return latest?new Date(latest).toLocaleTimeString('zh-CN',{hour12:false}):'等待遥测'
})
</script>
<template>
  <div class="page operations-overview">
    <div class="page-head"><div><span class="eyebrow">PRODUCTION OVERVIEW</span><h1>生产总览</h1><p>精密机电连续制造线运行指标、设备状态与出料趋势</p></div><div class="overview-actions"><span class="updated">最近遥测 <b>{{freshness}}</b></span><RouterLink to="/twin" class="btn primary">进入三维工作台 <ArrowUpRight class="icon"/></RouterLink></div></div>
    <section class="metric-grid overview-metrics"><article v-for="(item,index) in metrics" :key="item.label" class="metric-card" :class="item.color"><div><span class="label">{{item.label}}</span><strong>{{item.value}}<small>{{item.unit}}</small></strong><span class="metric-note">{{item.note}}</span></div><span class="metric-icon"><component :is="item.icon"/></span><span class="metric-number">0{{index+1}}</span></article></section>
    <div class="workspace-heading"><div><i class="live-dot" :class="{muted:!store.connected}"></i><h2>数字产线 · 实时现场</h2><span>LIVE PRODUCTION</span></div><span :class="['status',status]">{{statusLabel(status)}}</span></div>
    <section class="continuous-preview panel">
      <iframe ref="previewFrame" src="/continuous-factory-web/v43.html?embed=1" title="连续制造线三维预览" loading="lazy" @load="sendPreviewTheme"></iframe>
      <div class="continuous-preview__label"><span>连续工艺 · 同源模型</span><b>托盘上料 → 滚筒输送 → 铣削加工 → 视觉复核</b></div>
    </section>
    <section class="process-ribbon panel"><div><span class="eyebrow">PROCESS CHAIN</span><h3>全流程工序追踪</h3></div><div class="process-stages"><RouterLink v-for="(stage,index) in stages" :key="stage.code" :to="{path:'/twin',query:{device:stage.modelCode}}"><span class="stage-index">{{String(index+1).padStart(2,'0')}}</span><span><b>{{stage.name}}</b><small>{{statusLabel(store.devices.find(item=>item.deviceCode===stage.code)?.status)}}</small></span><i :class="store.devices.find(item=>item.deviceCode===stage.code)?.status"></i></RouterLink></div></section>
    <section class="overview-bottom"><div class="panel trend-panel"><div class="panel-head"><div><span class="eyebrow">MEASURED PRODUCTION</span><h2>出料累计趋势</h2></div><RouterLink class="text-link" to="/analytics">统计分析 <ArrowUpRight/></RouterLink></div><EChart v-if="history.points.value.length>1" :option="outputOption" history/><div v-else class="empty"><span><b>{{history.loading.value?'读取历史采样中':'等待连续采样'}}</b>收到源产线出料数据后展示实测趋势</span></div><p class="chart-footnote">{{history.error.value||'仅展示最近可读取的真实采样；断线与缺失时段不补造数据。计数可能随模拟器重启归零。'}}</p></div><div class="panel activity-panel"><div class="panel-head"><div><span class="eyebrow">OPERATIONS FEED</span><h2>运行动态</h2></div><RouterLink to="/alarms" class="text-link">{{store.alarms.length}} 条待处理 <ArrowUpRight/></RouterLink></div><RouterLink v-if="store.alarms.length" to="/alarms" class="attention-banner"><span class="attention-dot"></span><div><b>有 {{store.alarms.length}} 条告警需要关注</b><small>{{store.alarms[0]?.title}}</small></div><ArrowUpRight/></RouterLink><div class="activity-list"><div v-for="event in store.events.slice(0,5)" :key="event.id"><i :class="event.type"></i><span>{{event.text}}</span><time>{{event.time}}</time></div><div v-if="!store.events.length" class="empty"><span><b>暂无状态变化</b>{{store.connected?'持续监听设备运行事件':'正在连接数据总线'}}</span></div></div><div class="health-summary"><ShieldCheck/><span>设备健康指数</span><b>{{store.healthScore}}<small>/100</small></b></div></div></section>
  </div>
</template>
<style scoped>
.overview-actions{display:flex;align-items:center;gap:18px}.updated{font-size:11px;color:var(--muted)}.updated b{display:block;font:13px Consolas;color:#c8d9e8;margin-top:6px}.overview-metrics .metric-card{min-height:144px}.overview-metrics strong{margin-top:17px}.overview-metrics strong small{margin-left:7px}.metric-note{display:block;font-size:11px;color:var(--muted);margin-top:13px}.metric-number{position:absolute;right:22px;bottom:18px;font:10px Consolas;color:#486078}.overview-metrics .blue .metric-icon{color:#7baeff;background:#5895ff12}.overview-metrics .green .metric-icon{color:#66d7a3;background:#38d69f12}.overview-metrics .violet .metric-icon{color:#aa9af6;background:#aa9af612}.workspace-heading{display:flex;align-items:center;justify-content:space-between;margin:29px 0 14px}.workspace-heading>div{display:flex;align-items:center;gap:10px}.workspace-heading h2{font-size:15px;margin:0;font-weight:600}.workspace-heading>div>span{font:9px Consolas;color:#617b91;letter-spacing:1px;margin-left:8px}.live-dot{height:6px;width:6px;background:#55d8ad;border-radius:50%;box-shadow:0 0 10px #55d8ad55}.live-dot.muted{background:var(--amber);box-shadow:none}.process-ribbon{margin-top:16px;display:flex;gap:25px;align-items:center;padding:21px}.process-ribbon>div:first-child{flex-shrink:0;padding-right:23px;border-right:1px solid var(--line)}.process-ribbon h3{font-size:13px;margin:5px 0}.process-stages{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));flex:1;gap:14px}.process-stages a{display:flex;align-items:center;gap:8px;min-width:0;text-decoration:none;color:var(--ink)}.process-stages a:hover b{color:var(--teal)}.stage-index{font:11px Consolas;color:#68849b}.process-stages b,.process-stages small{display:block;white-space:nowrap}.process-stages b{font-size:11px;font-weight:500}.process-stages small{font-size:10px;color:var(--muted);margin-top:6px}.process-stages i,.activity-list i{width:5px;height:5px;border-radius:50%;background:#657889;flex-shrink:0}.process-stages i.RUNNING,.activity-list i.RUNNING{background:var(--green)}.process-stages i.STOPPED,.activity-list i.STOPPED{background:var(--amber)}.process-stages i.FAULT,.process-stages i.INTERLOCK,.activity-list i.FAULT,.activity-list i.INTERLOCK{background:var(--red)}.overview-bottom{display:grid;grid-template-columns:1.25fr 1fr;gap:18px;margin-top:18px}.chart-footnote{padding:0 20px 16px;margin:0;font-size:10px;color:#728aa0;line-height:1.6}.activity-list{padding:5px 20px}.activity-list>div:not(.empty){display:flex;align-items:center;gap:9px;min-height:40px;border-bottom:1px solid #203247;font-size:11px}.activity-list span{flex:1;line-height:1.6}.activity-list time{font:10px Consolas;color:#7d95ab;white-space:nowrap}.health-summary{display:flex;align-items:center;gap:9px;padding:18px 20px;font-size:11px;color:#8ba3b9}.health-summary>svg{width:16px;color:var(--green)}.health-summary b{margin-left:auto;color:#e3edf6;font:22px Consolas}.health-summary small{font-size:11px;color:var(--muted);margin-left:4px}.attention-banner{display:flex;align-items:center;gap:10px;padding:13px 15px;margin:14px 18px 4px;background:#e7af4d0a;border:1px solid #e7af4d30;border-radius:6px;text-decoration:none;color:var(--amber)}.attention-banner b,.attention-banner small{display:block;font-size:11px}.attention-banner small{margin-top:5px;color:var(--muted)}.attention-banner>svg{width:15px;margin-left:auto}.attention-dot{width:6px;height:6px;border-radius:50%;background:var(--amber)}@media(max-width:1200px){.process-ribbon{display:block}.process-ribbon>div:first-child{border:0;padding:0 0 15px}.process-stages{gap:10px}}@media(max-width:900px){.overview-bottom{grid-template-columns:1fr}.overview-actions .updated{display:none}.process-stages{grid-template-columns:repeat(3,1fr);gap:20px}.workspace-heading>div>span{display:none}}@media(max-width:680px){.overview-actions{width:100%}.process-ribbon{padding:17px}.overview-metrics .metric-card{min-height:140px}.metric-note{font-size:10px;max-width:150px;line-height:1.6}.metric-number{display:none}}
.continuous-preview{position:relative;height:620px;overflow:hidden;background:#07131d}.continuous-preview iframe{display:block;width:100%;height:100%;border:0}.continuous-preview__label{position:absolute;left:18px;bottom:18px;display:flex;flex-direction:column;gap:4px;padding:10px 13px;border:1px solid rgba(39,215,199,.28);border-left:3px solid var(--teal);border-radius:4px;background:rgba(6,20,30,.84);pointer-events:none}.continuous-preview__label span{font:9px Consolas;color:#78cddd;letter-spacing:1px}.continuous-preview__label b{font-size:12px;color:#d8edf4}@media(max-width:900px){.continuous-preview{height:460px}}
</style>
