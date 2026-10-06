<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
const props = defineProps<{ option: any }>()
const chartStyle = computed(() => ({ height: `${props.option?.__height || 280}px` }))
const host = ref<HTMLDivElement>(); let chart: echarts.ECharts | undefined; let observer: ResizeObserver | undefined
onMounted(()=>{ chart=echarts.init(host.value!); chart.setOption(props.option); observer=new ResizeObserver(()=>chart?.resize()); observer.observe(host.value!) })
watch(()=>props.option, value=>chart?.setOption(value,true),{deep:true})
onUnmounted(()=>{observer?.disconnect();chart?.dispose()})
</script>
<template><div ref="host" class="chart" :style="chartStyle"></div></template>
