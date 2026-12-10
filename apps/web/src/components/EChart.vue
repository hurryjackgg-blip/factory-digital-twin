<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import * as echarts from 'echarts/core'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { DataZoomComponent, GridComponent, LegendComponent, TitleComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { theme } from '../composables/useTheme'
echarts.use([BarChart, LineChart, PieChart, DataZoomComponent, GridComponent, LegendComponent, TitleComponent, TooltipComponent, CanvasRenderer])
const props = defineProps<{ option: any; history?: boolean }>()
const browsing = ref(false)
const chartStyle = computed(() => ({ height: `${props.option?.__height || 280}px` }))
const light = computed(() => theme.value === 'light')
const SERIES_DARK = ['#50cce9', '#7aa6f8', '#5ad4a3', '#edbc6b', '#fa7c89']
const SERIES_LIGHT = ['#0f8fb0', '#2f6fd0', '#0e9a68', '#b0730f', '#d04452']
// 白天主题下把图表里写死的深色刻度/网格线换成浅色系，避免浅底上看不清。
const LIGHT_COLORS: Record<string, string> = {
  '#829cb1': '#5c768b', '#7694a9': '#5c768b', '#93a9bc': '#5c768b', '#7a99b3': '#5c768b',
  '#294052': '#c6d5e2', '#223448': '#dde7f0', '#182d40': '#dde7f0', '#30495f': '#c6d5e2',
  '#557c95': '#9fb6c6', '#0c1928': '#f4f8fb', '#294458': '#e6eef4', '#35516a': '#d3e0ea',
  '#152638': '#ffffff', '#e5eef7': '#16293a',
  '#50cce9': '#0f8fb0', '#7aa6f8': '#2f6fd0', '#5ad4a3': '#0e9a68', '#edbc6b': '#b0730f', '#fa7c89': '#d04452',
}
function mapColors(value: any): any {
  if (typeof value === 'string') return LIGHT_COLORS[value] ?? LIGHT_COLORS[value.toLowerCase()] ?? value
  if (Array.isArray(value)) return value.map(mapColors)
  if (value && typeof value === 'object') {
    const mapped: Record<string, any> = {}
    for (const [key, item] of Object.entries(value)) mapped[key] = mapColors(item)
    return mapped
  }
  return value
}
const host = ref<HTMLDivElement>(); let chart: echarts.ECharts | undefined; let observer: ResizeObserver | undefined
let updateFrame = 0
let disposed = false
function option(value: any) {
  const { __height, ...configuration } = value || {}
  const base = {
    backgroundColor: 'transparent', color: light.value ? SERIES_LIGHT : SERIES_DARK,
    textStyle: {fontFamily:'Segoe UI, Microsoft YaHei',fontSize:11,color:light.value?'#4f6a7e':'#93a9bc'},
    animationDuration: 0, animationDurationUpdate: 0,
    ...configuration,
    tooltip: { backgroundColor:light.value?'#ffffff':'#152638',borderColor:light.value?'#cfdde9':'#35516a',padding:11,textStyle:{color:light.value?'#16293a':'#e5eef7',fontSize:11},confine:true,...configuration.tooltip },
    animation: configuration.animation === true && !matchMedia('(prefers-reduced-motion: reduce)').matches,
    ...(props.history ? {
      grid: { ...configuration.grid, bottom: Math.max(configuration.grid?.bottom || 0, 72) },
      dataZoom: [
        { id: 'history-slider', type: 'slider', xAxisIndex: 0, start: 60, end: 100, bottom: 8, height: 22, left: configuration.grid?.left || 48, right: configuration.grid?.right || 24, realtime: true, filterMode: 'none', borderColor: light.value?'#c6d5e2':'#30495f', backgroundColor: light.value?'#f4f8fb':'#0c1928', fillerColor: light.value?'#0f8fb022':'#50cce922', dataBackground: { lineStyle: { color: light.value?'#9fb6c6':'#557c95' }, areaStyle: { color: light.value?'#e6eef4':'#294458' } }, selectedDataBackground: { lineStyle: { color: light.value?'#0f8fb0':'#50cce9' }, areaStyle: { color: light.value?'#0f8fb044':'#50cce944' } }, textStyle: { color: light.value?'#4f6a7e':'#93a9bc', fontSize: 9 }, brushSelect: false },
        { id: 'history-pan', type: 'inside', xAxisIndex: 0, start: 60, end: 100, filterMode: 'none', zoomOnMouseWheel: 'ctrl', moveOnMouseMove: true, moveOnMouseWheel: false },
      ],
    } : {}),
  }
  return light.value ? mapColors(base) : base
}
function browseHistory() {
  if (!props.history) return
  // Freeze the rendered dataset as well as the zoom range. Incoming telemetry
  // must not shift old sample indices or reset a drag already in progress.
  browsing.value = true
  cancelAnimationFrame(updateFrame)
}
function returnToLive() {
  cancelAnimationFrame(updateFrame)
  browsing.value = false
  chart?.setOption(option(props.option), { notMerge: false, replaceMerge: ['series'], lazyUpdate: false })
}
onMounted(()=>{ chart=echarts.init(host.value!,undefined,{renderer:'canvas'}); chart.setOption(option(props.option)); chart.on('datazoom',browseHistory); observer=new ResizeObserver(()=>chart?.resize()); observer.observe(host.value!) })
watch(()=>props.option, value=>{
  cancelAnimationFrame(updateFrame)
  if (browsing.value) return
  updateFrame=requestAnimationFrame(()=>{
    if (!disposed && !browsing.value) chart?.setOption(option(value),{notMerge:false,replaceMerge:['series'],lazyUpdate:false})
  })
},{deep:true})
watch(theme, ()=>{
  if (browsing.value) return
  cancelAnimationFrame(updateFrame)
  updateFrame=requestAnimationFrame(()=>{
    if (!disposed && !browsing.value) chart?.setOption(option(props.option),{notMerge:false,replaceMerge:['series'],lazyUpdate:false})
  })
})
onUnmounted(()=>{disposed=true;cancelAnimationFrame(updateFrame);observer?.disconnect();chart?.off('datazoom',browseHistory);chart?.dispose()})
</script>
<template><div class="chart-shell"><div v-if="history" class="history-navigation"><span>{{ browsing ? '历史浏览 · 画面已固定' : '实时跟随' }}</span><small>拖动下方时间轴或图表查看前后记录</small><button v-if="browsing" type="button" @click="returnToLive">返回实时</button></div><div ref="host" class="chart" :style="chartStyle"></div></div></template>
<style scoped>
.chart-shell{min-width:0}.history-navigation{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:8px 16px 2px;font-size:10px;color:#72d5e6}.history-navigation small{font-size:10px;color:#829cb1}.history-navigation button{margin-left:auto;border:1px solid #31546a;border-radius:5px;padding:5px 9px;background:#142b3e;color:#8de2f0;cursor:pointer;font-size:10px}.history-navigation button:disabled{opacity:.45;cursor:default}
</style>
