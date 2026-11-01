<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import * as echarts from 'echarts/core'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TitleComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
echarts.use([BarChart, LineChart, PieChart, GridComponent, LegendComponent, TitleComponent, TooltipComponent, CanvasRenderer])
const props = defineProps<{ option: any }>()
const chartStyle = computed(() => ({ height: `${props.option?.__height || 280}px` }))
const host = ref<HTMLDivElement>(); let chart: echarts.ECharts | undefined; let observer: ResizeObserver | undefined
let updateFrame = 0
function option(value: any) {
  const { __height, ...configuration } = value || {}
  return {
    backgroundColor: 'transparent', color: ['#50cce9','#7aa6f8','#5ad4a3','#edbc6b','#fa7c89'],
    textStyle: {fontFamily:'Segoe UI, Microsoft YaHei',fontSize:11,color:'#93a9bc'},
    animationDuration: 300, animationDurationUpdate: 300,
    ...configuration,
    tooltip: { backgroundColor:'#152638',borderColor:'#35516a',padding:11,textStyle:{color:'#e5eef7',fontSize:11},confine:true,...configuration.tooltip },
    animation: !matchMedia('(prefers-reduced-motion: reduce)').matches,
  }
}
onMounted(()=>{ chart=echarts.init(host.value!,undefined,{renderer:'canvas'}); chart.setOption(option(props.option)); observer=new ResizeObserver(()=>chart?.resize()); observer.observe(host.value!) })
watch(()=>props.option, value=>{cancelAnimationFrame(updateFrame);updateFrame=requestAnimationFrame(()=>chart?.setOption(option(value),{notMerge:false,replaceMerge:['series'],lazyUpdate:true}))},{deep:true})
onUnmounted(()=>{cancelAnimationFrame(updateFrame);observer?.disconnect();chart?.dispose()})
</script>
<template><div ref="host" class="chart" :style="chartStyle"></div></template>
