<script setup lang="ts">
import { useFactoryStore } from '../stores/factory'
const store=useFactoryStore()
</script>
<template><div class="line-chip"><span>当前产线</span><b>{{ store.currentLine.name }}</b></div></template>
<style scoped>
.line-chip{display:flex;align-items:center;gap:10px;min-height:40px;padding:0 16px;border:1px solid rgba(255,255,255,.8);border-radius:999px;background:rgba(255,255,255,.6);color:var(--ink);box-shadow:var(--shadow-sm);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px)}
.line-chip span{font-size:9px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted-2)}
.line-chip b{font-size:12px;color:var(--teal-strong);white-space:nowrap}
</style>
