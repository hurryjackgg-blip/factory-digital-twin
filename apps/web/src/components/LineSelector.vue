<script setup lang="ts">
import { useFactoryStore } from '../stores/factory'
const store=useFactoryStore()
</script>
<template><div class="line-chip"><span>当前产线</span><b>{{ store.currentLine.name }}</b></div></template>
<style scoped>.line-chip{display:flex;align-items:center;gap:10px;min-height:38px;padding:0 13px;border:1px solid #2a455b;border-radius:2px;background:linear-gradient(135deg,#122235,#0c1826);color:var(--ink);box-shadow:inset 2px 0 var(--teal)}.line-chip span{font-size:9px;color:var(--muted);letter-spacing:.5px}.line-chip b{font-size:11px;color:var(--teal);white-space:nowrap;font-weight:600}</style>
