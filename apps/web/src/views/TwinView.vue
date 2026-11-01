<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { ArrowUpRight } from '@lucide/vue'
import TwinWorkstation from '../components/TwinWorkstation.vue'
</script>
<template><div class="page twin-page"><div class="page-head"><div><span class="eyebrow">3D DIGITAL TWIN</span><h1>三维数字孪生</h1><p>展示产线三维模型、设备实时状态与工序定位</p></div><RouterLink to="/lines" class="btn">生产线控制台 <ArrowUpRight class="icon"/></RouterLink></div><TwinWorkstation/></div></template>
<style scoped>.twin-page{padding-bottom:24px}.twin-page .page-head h1{font-size:25px}@media(max-width:680px){.twin-page .page-head h1{font-size:21px}}</style>
