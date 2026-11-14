<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Crosshair, Maximize2, RotateCcw, Tags } from '@lucide/vue'
import LineSelector from '../components/LineSelector.vue'
import ThreeScene from '../components/ThreeScene.vue'
import { modelAssetCode } from '../components/modelMotion'
import { metricName, metricUnit, statusLabel, useFactoryStore } from '../stores/factory'
const store=useFactoryStore(),selected=ref(''),labelsOn=ref(true),scene=ref<InstanceType<typeof ThreeScene>>()
const device=computed(()=>store.devices.find(item=>item.deviceCode===selected.value)||store.lineDevices[0]);const fault=computed(()=>store.lineStatus(store.selectedLine)==='FAULT'),running=computed(()=>store.lineStatus(store.selectedLine)==='RUNNING')
const valueLabel: Record<string,string> = { AUTO:'自动模式', MANUAL:'手动模式', MAINTENANCE:'检修模式', TRUE:'是', FALSE:'否' }
const displayValue = (value:any) => typeof value === 'boolean' ? (value ? '是' : '否') : (valueLabel[String(value)] || value)
watch(() => store.selectedLine, () => { selected.value = '' })
function fullscreen(){const element=document.querySelector('.twin-workspace');if(!document.fullscreenElement)element?.requestFullscreen();else document.exitFullscreen()}
</script>
<template><div class="twin-page"><div class="twin-toolbar"><div><span class="eyebrow">三维数字孪生（3D DIGITAL TWIN）</span><h1>三维数字孪生监控</h1></div><LineSelector/><div class="control-row"><button class="btn labels-toggle" :class="{active:labelsOn}" title="显示/隐藏设备标注" @click="labelsOn=!labelsOn"><Tags/></button><button class="btn" title="复位视角" @click="scene?.resetView()"><RotateCcw/></button><button class="btn" title="进入全屏" @click="fullscreen"><Maximize2/></button></div></div><section class="twin-workspace"><div class="scene-wrap"><ThreeScene :key="store.selectedLine" ref="scene" :devices="store.devices" :connected="store.connected" :running="running" :fault="fault" :line-code="store.selectedLine" :merged="store.currentLine.sourceLines.length > 1" :selected-code="selected" :show-labels="labelsOn" @select="selected=$event"/><div class="scene-hint"><Crosshair/>拖动旋转视角 · 滚轮缩放 · 点击设备查看参数</div><div class="scene-state"><span :class="['status',store.lineStatus(store.selectedLine)]">{{ statusLabel(store.lineStatus(store.selectedLine)) }}</span><b>{{ store.currentLine.name }}</b><small>{{ store.currentLine.displayCode }} · {{ store.currentLine.product }}</small></div></div><aside class="twin-side"><header><span class="eyebrow">已选设备（SELECTED ASSET）</span><h2>{{ device?.deviceName || '选择场景设备' }}</h2><p>{{ device?.deviceCode || '点击模型中的设备' }}<template v-if="device && modelAssetCode(device.deviceCode) !== device.deviceCode"> · 模型资产 {{ modelAssetCode(device.deviceCode) }}</template></p><span v-if="device" :class="['status',device.status]">{{ statusLabel(device.status) }}</span></header><div class="asset-metrics"><div v-for="(value,key) in device?.metrics" :key="key"><span>{{ metricName(String(key)) }}</span><b>{{ key==='detected'?(value?'检测到物料':'无物料'):displayValue(value) }} <small>{{ metricUnit(String(key),device?.deviceType) }}</small></b></div></div><div class="asset-list"><h3>产线设备</h3><button v-for="item in store.lineDevices" :key="item.deviceCode" :class="{active:selected===item.deviceCode}" @click="selected=item.deviceCode"><i :class="item.status"></i><span>{{ item.deviceName }}<small>{{ item.deviceCode }}</small></span><b>{{ statusLabel(item.status) }}</b></button></div></aside></section></div></template>
<style scoped>.twin-page{padding:18px 22px 25px;height:calc(100vh - 99px);min-height:650px;display:flex;flex-direction:column}.twin-toolbar{display:flex;align-items:center;gap:20px;margin-bottom:13px}.twin-toolbar>div:first-child{margin-right:auto}.twin-toolbar h1{font-size:19px;margin:0}.twin-toolbar .btn{width:36px;padding:0}.twin-toolbar .btn svg{width:16px}.twin-workspace{flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1fr) 290px;border:1px solid #ccd7da;background:#dfe6e8;overflow:hidden}.scene-wrap{position:relative;min-width:0;min-height:0}.scene-wrap :deep(.three-host){height:100%;min-height:100%}.scene-hint{position:absolute;left:16px;bottom:15px;padding:8px 10px;background:#ffffffe8;color:#51656d;font-size:9px;display:flex;align-items:center;gap:6px}.scene-hint svg{width:13px}.scene-state{position:absolute;left:16px;top:16px;padding:12px 14px;background:#10272be8;color:white;min-width:170px}.scene-state b,.scene-state small{display:block}.scene-state b{font-size:13px;margin:8px 0 4px}.scene-state small{font-size:9px;color:#93afb1}.twin-side{background:#fff;border-left:1px solid #ccd7da;overflow:auto}.twin-side>header{padding:20px;border-bottom:1px solid var(--line)}.twin-side h2{font-size:17px;margin:7px 0 4px}.twin-side header p{font:10px Consolas;color:var(--muted);margin:0 0 12px}.asset-metrics{padding:8px 20px}.asset-metrics>div{padding:10px 0;border-bottom:1px solid #edf1f3;display:flex;justify-content:space-between}.asset-metrics span{font-size:10px;color:var(--muted)}.asset-metrics b{font-size:12px}.asset-metrics small{font-size:9px;color:var(--muted)}.asset-list{padding:12px}.asset-list h3{font-size:11px;padding:0 7px}.asset-list button{width:100%;min-height:46px;padding:7px;border:0;background:#fff;display:grid;grid-template-columns:10px 1fr auto;gap:7px;align-items:center;text-align:left;cursor:pointer}.asset-list button:hover,.asset-list button.active{background:#edf5f5}.asset-list i{width:6px;height:6px;border-radius:50%;background:#aaa}.asset-list i.RUNNING{background:var(--green)}.asset-list i.FAULT{background:var(--red)}.asset-list span,.asset-list small{display:block}.asset-list span{font-size:10px}.asset-list small{font:8px Consolas;color:var(--muted);margin-top:3px}.asset-list b{font-size:9px;font-weight:500;color:var(--muted)}@media(max-width:900px){.twin-page{height:auto;min-height:0}.twin-toolbar{align-items:flex-start;flex-wrap:wrap}.twin-toolbar .segmented{order:3;width:100%;overflow:auto}.twin-toolbar .segmented button{white-space:nowrap}.twin-workspace{display:block}.scene-wrap{height:520px}.twin-side{border-left:0;border-top:1px solid var(--line)}}@media(max-width:600px){.twin-page{padding:12px}.scene-wrap{height:430px}.scene-hint{display:none}}</style>

<style scoped>
/* —— v2 视觉：孪生工作区与设备侧栏 —— */
.twin-page{height:calc(100vh - 146px);min-height:620px;padding:18px 20px 22px}
.twin-toolbar{margin-bottom:14px;gap:18px}
.twin-toolbar h1{font-size:23px;letter-spacing:-.015em;margin-top:2px}
.twin-toolbar .btn{width:38px;border-radius:12px}
.twin-toolbar .btn.active{border-color:rgba(11,139,140,.45);color:var(--teal-strong);background:rgba(11,139,140,.10)}
.twin-workspace{
  grid-template-columns:minmax(0,1fr) 310px;border:1px solid rgba(255,255,255,.66);border-radius:19px;
  background:rgba(255,255,255,.45);
  box-shadow:0 1px 1px rgba(255,255,255,.75) inset,0 30px 60px -40px rgba(9,38,44,.6);
  backdrop-filter:blur(18px) saturate(1.15);-webkit-backdrop-filter:blur(18px) saturate(1.15);
}
.scene-wrap{background:radial-gradient(120% 90% at 50% 0%,#eef4f4,#dfe8e9);border-radius:18px 0 0 18px}
.scene-hint{
  left:18px;bottom:17px;padding:8px 13px;border-radius:var(--pill);
  background:rgba(255,255,255,.72);border:1px solid rgba(255,255,255,.85);
  color:#51656d;font-size:9.5px;box-shadow:0 8px 20px -18px rgba(9,38,44,.6);
  backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);
}
.scene-state{
  left:18px;top:18px;padding:15px 17px;min-width:190px;border-radius:16px;
  background:linear-gradient(160deg,rgba(10,44,50,.86),rgba(7,28,33,.82));
  border:1px solid rgba(255,255,255,.14);
  box-shadow:0 22px 44px -26px rgba(3,20,25,.9),0 1px 0 rgba(255,255,255,.14) inset;
  backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);
}
.scene-state b{font-size:14px;margin:9px 0 5px}
.scene-state small{font-size:9.5px;color:#9cbabc}
.twin-side{background:rgba(255,255,255,.52);border-left:1px solid rgba(12,48,56,.07);border-radius:0 18px 18px 0}
.twin-side>header{padding:22px;border-bottom:1px solid rgba(12,48,56,.07)}
.twin-side h2{font-size:19px;margin:8px 0 5px;letter-spacing:-.01em}
.twin-side header p{font:10px var(--font-mono);margin:0 0 13px}
.asset-metrics{padding:6px 22px}
.asset-metrics>div{padding:12px 0;border-bottom:1px solid rgba(12,48,56,.06)}
.asset-metrics span{font-size:10.5px}
.asset-metrics b{font-size:13px;font-variant-numeric:tabular-nums}
.asset-metrics small{font-size:9px}
.asset-list{padding:14px}
.asset-list h3{font-size:10.5px;padding:0 9px;margin:4px 0 8px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted-2)}
.asset-list button{min-height:48px;padding:8px 10px;border-radius:12px;background:transparent;transition:background .16s ease}
.asset-list button:hover{background:rgba(255,255,255,.6)}
.asset-list button.active{background:linear-gradient(120deg,rgba(11,139,140,.14),rgba(255,255,255,.55));box-shadow:0 1px 0 rgba(255,255,255,.7) inset}
.asset-list i{width:7px;height:7px;box-shadow:0 0 0 3px rgba(152,167,174,.12)}
.asset-list span{font-size:11px}
.asset-list small{font-size:8.5px;margin-top:4px}
.asset-list b{font-size:9px}
@media(max-width:680px){
  .scene-state{left:12px;top:12px;padding:11px 13px;min-width:0}
  .scene-state b{font-size:12.5px;margin:7px 0 0}
  .scene-state small{display:none}
  .labels-toggle{display:none}
}
</style>
