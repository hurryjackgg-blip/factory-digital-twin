<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { ArrowUpRight } from '@lucide/vue'
import TwinWorkstation from '../components/TwinWorkstation.vue'
</script>
<template><div class="page twin-page"><div class="page-head"><div><span class="eyebrow">DIGITAL TWIN WORKSPACE</span><h1>让每一台设备，都清晰可见</h1><p>从整线运行到设备细节，在三维场景中追踪生产状态</p></div><RouterLink to="/lines" class="btn">生产线控制台 <ArrowUpRight class="icon"/></RouterLink></div><TwinWorkstation/></div></template>
<style scoped>.twin-page{padding-bottom:24px}.twin-page .page-head h1{font-size:25px}@media(max-width:680px){.twin-page .page-head h1{font-size:21px}}</style>
