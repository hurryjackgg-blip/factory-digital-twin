<script setup lang="ts">
import { lines, useFactoryStore } from '../stores/factory'
const store=useFactoryStore()
</script>
<template><div class="segmented"><button v-for="line in lines" :key="line.code" :class="{active:store.selectedLine===line.code}" @click="store.selectedLine=line.code">{{ line.name }}</button></div></template>
