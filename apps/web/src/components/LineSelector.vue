<script setup lang="ts">
import { useFactoryStore } from '../stores/factory'
const store=useFactoryStore()
</script>
<template><div class="line-chip"><span>当前产线</span><b>{{ store.currentLine.name }}</b></div></template>
<style scoped>.line-chip{display:flex;align-items:center;gap:9px;min-height:36px;padding:0 12px;border:1px solid #cdd8dd;border-radius:4px;background:#fff;color:var(--ink)}.line-chip span{font-size:9px;color:var(--muted)}.line-chip b{font-size:12px;color:var(--teal);white-space:nowrap}</style>
