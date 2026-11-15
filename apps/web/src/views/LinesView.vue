<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { CircleStop, Flame, Play, RotateCcw, TriangleAlert, Wrench } from '@lucide/vue'
import LineSelector from '../components/LineSelector.vue'
import { commandErrorMessage } from '../services/api'
import { deviceNames, statusLabel, useFactoryStore } from '../stores/factory'
import './LinesView.layout.css'

const store = useFactoryStore()
const feedback = ref(''), pending = ref(''), selectedCode = ref('')
const controller = computed(() => store.safetyController)
const mode = computed(() => String(controller.value?.metrics?.mode || 'AUTO'))
const selectedDevice = computed(() => store.lineDevices.find(device => device.deviceCode === selectedCode.value) || store.lineDevices[0])
const manualNextDevice = computed(() => {
  const sourceController = store.safetyControllers.find(item => item.lineCode === selectedDevice.value?.lineCode) || controller.value
  return String(sourceController?.metrics?.manualNextDevice || '')
})
const manualNextName = computed(() => store.devices.find(item => item.deviceCode === manualNextDevice.value)?.deviceName || manualNextDevice.value)
const manualCycleCount = computed(() => Number(controller.value?.metrics?.manualCycleCount || 0))
const ack = computed(() => store.lastCommandAck(store.selectedLine))
const jogAllowed = computed(() => mode.value === 'MAINTENANCE' || (mode.value === 'MANUAL' && selectedDevice.value?.deviceCode === manualNextDevice.value))
const faults = computed(() => store.lineDevices.filter(device => device.status === 'FAULT'))
const modeInfo = computed(() => ({
  AUTO: { name: '自动模式', detail: '压印与分拣包装两段工序按节拍联动；任一设备故障时整线停机，保留唯一故障源。' },
  MANUAL: { name: '手动模式', detail: '操作员只能按生产顺序逐段低速点动，最高 8% 速度；不能跳过前置工序，不允许整线启动，所有工艺联锁和人身保护全部有效。' },
  MAINTENANCE: { name: '检修模式', detail: '维护工程师单机检修点动，最高 20% 速度；可解除部分工艺联锁，但急停、光栅、漏电和消防保护不可旁路。' },
}[mode.value] || { name: mode.value, detail: '' }))

watch(() => store.selectedLine, () => { selectedCode.value = ''; feedback.value = '' })

async function lineControl(command: string) {
  pending.value = command; feedback.value = '正在下发整线指令'
  try {
    await store.command(store.selectedLine, command)
    feedback.value = ({ START: '自动联动启动指令已发送', STOP: '整线停止指令已发送', RESET: '全部设备故障已复位，产线保持停止' }[command] || '指令已发送')
  } catch (error) { feedback.value = commandErrorMessage(error, '整线指令发送失败，请检查当前运行模式和设备状态') }
  finally { pending.value = '' }
}

async function deviceControl(command: string) {
  if (!selectedDevice.value) return
  pending.value = `${command}:${selectedDevice.value.deviceCode}`; feedback.value = `正在向 ${selectedDevice.value.deviceName} 下发指令`
  try {
    await store.deviceCommand(store.selectedLine, selectedDevice.value.deviceCode, command)
    feedback.value = command === 'INJECT_FAULT'
      ? `${selectedDevice.value.deviceName} 故障已注入，监控规则将自动停线并生成告警`
      : command === 'CLEAR_FAULT' ? `${selectedDevice.value.deviceName} 故障已复位，请确认后重新启动`
      : `${selectedDevice.value.deviceName} 已进入${mode.value === 'MAINTENANCE' ? '限速检修（可单机排障）' : '按工艺顺序手动'}点动`
  } catch (error) { feedback.value = commandErrorMessage(error, '设备指令发送失败，请检查当前权限或安全联锁') }
  finally { pending.value = '' }
}

</script>

<template>
  <div class="page">
    <div class="page-head"><div><h1>生产线控制台</h1><p>按工序监测整线设备、诊断单点故障并执行联动处置</p></div><LineSelector/></div>
    <section class="line-banner panel"><div><span class="mono">{{ store.currentLine.displayCode }}</span><h2>{{ store.currentLine.name }}</h2><p>当前产品：{{ store.currentLine.product }}　·　当班：{{ store.currentLine.shift }}</p></div><div class="line-kpis"><div><span>实际产量</span><b>{{ store.lineMetrics(store.selectedLine).output }} 件</b></div><div><span>输送速度</span><b>{{ store.lineMetrics(store.selectedLine).speed }} m/s</b></div><div><span>电机温度</span><b>{{ store.lineMetrics(store.selectedLine).temperature }} °C</b></div><span :class="['status',store.lineStatus(store.selectedLine)]">{{ statusLabel(store.lineStatus(store.selectedLine)) }}</span></div></section>

    <section class="process panel"><div class="panel-head"><div><span class="eyebrow">PROCESS FLOW</span><h2>生产工序联动</h2></div><span>点击设备查看监测和单机控制 · 横向滚动查看更多</span></div><div class="flow"><template v-for="(device,index) in store.lineDevices" :key="device.deviceCode"><article :class="{selected:selectedDevice?.deviceCode===device.deviceCode}" @click="selectedCode=device.deviceCode"><span class="step">{{ String(index+1).padStart(2,'0') }}</span><div class="machine"><i :style="{background:device.status==='RUNNING'?'var(--green)':device.status==='FAULT'?'var(--red)':'#aab7bd'}"></i><b>{{ device.deviceName || deviceNames[device.deviceType] }}</b><small>{{ device.deviceCode }}</small></div><span :class="['status',device.status]">{{ statusLabel(device.status) }}</span></article><div v-if="index<store.lineDevices.length-1" class="connector"><i></i><span>›</span></div></template><div v-if="!store.lineDevices.length" class="empty">等待设备数据</div></div></section>

    <section class="control-area">
      <div class="panel control-panel"><div class="panel-head"><h2><Wrench/>生产控制台</h2><span>{{ modeInfo.name }}</span></div><div class="mode-note"><b>{{ modeInfo.name }}</b><p>{{ modeInfo.detail }}</p><small v-if="mode==='MANUAL'">当前允许点动：{{ manualNextName || '等待安全 PLC' }}<span v-if="manualCycleCount"> · 已完成 {{ manualCycleCount }} 轮</span></small><small v-else-if="mode==='MAINTENANCE'">检修规则：可选择任意无故障设备点动</small></div><div class="control-block"><label>整线控制</label><div><button class="btn primary" :disabled="!!pending||mode!=='AUTO'||faults.length>0||store.lineStatus(store.selectedLine)==='RUNNING'" @click="lineControl('START')"><Play/>启动整线</button><button class="btn" :disabled="!!pending||store.lineStatus(store.selectedLine)==='STOPPED'" @click="lineControl('STOP')"><CircleStop/>停止整线</button><button class="btn" :disabled="!!pending||!faults.length" @click="lineControl('RESET')"><RotateCcw/>全部复位</button></div></div><div class="control-block device-control"><label>选中工序</label><b>{{ selectedDevice?.deviceName || '请选择设备' }} <small>{{ selectedDevice?.deviceCode }}</small></b><div><button class="btn danger" :disabled="!!pending||!selectedDevice||selectedDevice.status==='FAULT'" @click="deviceControl('INJECT_FAULT')"><TriangleAlert/>注入单机故障</button><button class="btn" :disabled="!!pending||selectedDevice?.status!=='FAULT'" @click="deviceControl('CLEAR_FAULT')"><RotateCcw/>复位该设备</button><button class="btn" :disabled="!!pending||!jogAllowed||selectedDevice?.status==='FAULT'" @click="deviceControl('JOG')"><Play/>{{ mode==='MAINTENANCE' ? '检修点动' : '顺序点动' }}</button><button class="btn danger" :disabled="!!pending||selectedDevice?.deviceType!=='MOTOR'||selectedDevice?.metrics?.overheatActive===true" @click="deviceControl('OVERHEAT')"><Flame/>模拟过热</button><button class="btn" :disabled="!!pending||selectedDevice?.metrics?.overheatActive!==true" @click="deviceControl('COOL_DOWN')"><RotateCcw/>降温</button></div></div><p class="feedback">{{ feedback || '故障注入后仅故障设备标记为故障，其余工序按当前模式联动停机' }}<b v-if="ack">最近指令 {{ ack.command }}：{{ ack.accepted ? '已执行' : '被拒绝' }} · {{ ack.reason }}</b></p></div>
    </section>

  </div>
</template>

<style scoped>
.line-banner{padding:20px 22px;display:flex;justify-content:space-between;align-items:center;border-left:4px solid var(--teal)}.line-banner h2{margin:5px 0;font-size:20px}.line-banner p{font-size:11px;color:var(--muted);margin:0}.line-kpis{display:flex;align-items:center;gap:32px}.line-kpis div span,.line-kpis div b{display:block}.line-kpis div span{font-size:9px;color:var(--muted)}.line-kpis div b{font-size:14px;margin-top:5px}.process{margin-top:14px}.flow{padding:25px 20px;display:flex;align-items:center;overflow:auto}.flow article{min-width:126px;text-align:center;cursor:pointer;padding:5px;border:1px solid transparent;border-radius:5px}.flow article.selected{border-color:var(--teal);background:#f1f9f8}.step{display:block;color:#94a3aa;font:10px Consolas;margin-bottom:8px}.machine{position:relative;min-height:82px;padding:17px 8px;border:1px solid #d6e0e4;background:#f8fafb;border-radius:5px}.machine i{width:7px;height:7px;border-radius:50%;background:#aab7bd}.machine i{position:absolute;top:8px;right:8px}.machine b,.machine small{display:block}.machine b{font-size:12px}.machine small{font:9px Consolas;color:#778991;margin-top:7px}.flow .status{margin-top:10px}.connector{min-width:35px;display:flex;align-items:center;color:#7f999d}.connector i{height:1px;flex:1;background:#a8babc}.connector span{font-size:17px}.control-area{margin-top:16px}.panel-head h2{display:flex;align-items:center;gap:7px}.panel-head h2 svg{width:17px}.control-panel{min-width:0}.mode-note{margin:16px 18px 8px;padding:12px;background:#eef7f6;border-left:3px solid var(--teal)}.mode-note b{font-size:12px}.mode-note p{font-size:10px;color:var(--muted);line-height:1.55;margin:5px 0 0}.control-block{padding:10px 18px}.control-block label{display:block;font-size:9px;color:var(--muted);margin-bottom:8px}.control-block>div{display:flex;gap:7px;flex-wrap:wrap}.control-block .btn svg{width:15px}.device-control{border-top:1px solid var(--line)}.device-control>b{display:block;font-size:12px;margin-bottom:10px}.device-control small{font:9px Consolas;color:var(--muted);margin-left:5px}.feedback{font-size:10px;color:var(--muted);background:#f4f7f8;padding:10px;margin:8px 18px 18px}
@media(max-width:800px){.line-banner{display:block}.line-kpis{margin-top:20px;gap:17px;flex-wrap:wrap}.flow{padding-inline:12px}.control-panel{min-width:0}}
</style>

<style scoped>
.line-kpis div b { font-variant-numeric: tabular-nums; transition: color .28s ease, opacity .28s ease; }
.line-kpis .status { white-space: nowrap; transition: color .28s ease, background-color .28s ease, border-color .28s ease; }
.line-kpis .status::before { transition: background-color .28s ease, box-shadow .28s ease; }
</style>

<style scoped>
/* —— v2 视觉：产线横幅、工序节点与生产控制台 —— */
.line-banner{padding:24px 26px;border-left:3px solid rgba(11,139,140,.65);background:linear-gradient(120deg,rgba(255,255,255,.9),rgba(236,248,247,.66) 55%,rgba(255,255,255,.72))}
.line-banner h2{font-size:22px;margin:7px 0 6px;letter-spacing:-.015em}
.line-banner p{font-size:11.5px}
.line-kpis{gap:0}
.line-kpis div{padding:2px 24px;border-left:1px solid rgba(12,48,56,.08)}
.line-kpis div:first-child{padding-left:0;border-left:0}
.line-kpis div span{font-size:9.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted-2)}
.line-kpis div b{font-size:17px;margin-top:7px;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.line-kpis .status{margin-left:26px}

.process{margin-top:16px;position:relative}
.process::after{content:"";position:absolute;right:1px;top:60px;bottom:10px;width:46px;background:linear-gradient(90deg,rgba(250,252,252,0),rgba(250,252,252,.88));pointer-events:none;border-radius:0 18px 0 0}
.flow{padding:26px 22px 22px;gap:0;scrollbar-width:thin}
.flow article{min-width:140px;padding:8px;border-radius:16px;border:1px solid transparent;transition:background .18s ease,border-color .18s ease,transform .18s ease,box-shadow .18s ease}
.flow article:hover{background:rgba(255,255,255,.55);border-color:rgba(12,48,56,.08)}
.flow article.selected{background:rgba(255,255,255,.82);border-color:rgba(11,139,140,.45);box-shadow:var(--shadow-sm),0 0 0 3px rgba(11,139,140,.08);transform:translateY(-2px)}
.step{display:inline-flex;align-items:center;justify-content:center;padding:2px 8px;margin-bottom:9px;border-radius:var(--pill);background:rgba(12,48,56,.06);color:#5d757e;font:600 9.5px var(--font-mono);letter-spacing:.12em}
.machine{position:relative;min-height:96px;padding:22px 10px 18px;border:1px solid rgba(12,48,56,.08);background:linear-gradient(160deg,rgba(255,255,255,.92),rgba(243,249,249,.72));border-radius:14px;box-shadow:0 1px 0 rgba(255,255,255,.85) inset,0 10px 22px -20px rgba(9,38,44,.6)}
.machine i{width:8px;height:8px;border-radius:50%;box-shadow:0 0 0 3px rgba(152,167,174,.14)}
.machine i{position:absolute;top:10px;right:10px}
.machine b{font-size:12.5px;letter-spacing:-.005em}
.machine small{font:9.5px var(--font-mono);color:#778991;margin-top:8px}
.flow .status{margin-top:11px;font-size:9.5px;padding:3px 8px}
.connector{min-width:42px;color:#8fa5aa}
.connector i{background:linear-gradient(90deg,rgba(12,48,56,.06),rgba(12,48,56,.22),rgba(12,48,56,.06))}
.connector span{font-size:18px;opacity:.7}

.control-area{margin-top:18px}
.panel-head h2 svg{color:var(--teal)}
.mode-note{margin:18px 12px 18px 20px;padding:16px 17px;background:linear-gradient(150deg,rgba(11,139,140,.11),rgba(255,255,255,.52));border-left:3px solid rgba(11,139,140,.55);border-radius:0 14px 14px 0}
.mode-note b{font-size:12.5px;letter-spacing:.01em}
.mode-note p{font-size:10.5px;line-height:1.65;margin:6px 0 0}
.mode-note small{display:block;margin-top:9px;font-size:10px;color:var(--teal-strong)}
.control-block label{font-size:9.5px;letter-spacing:.09em;text-transform:uppercase;color:var(--muted-2);margin-bottom:10px}
.control-block>div{gap:8px}
.device-control>b{font-size:13px;margin-bottom:12px}
.device-control small{font-size:9.5px;padding:2px 6px;border-radius:6px;background:rgba(12,48,56,.05)}
.feedback{margin:10px 20px 20px;padding:12px 14px;border:1px dashed rgba(12,48,56,.14);border-radius:12px;background:rgba(255,255,255,.45);font-size:10.5px;line-height:1.6}
@media(max-width:800px){
  .line-kpis{margin-top:20px;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
  .line-kpis div{padding:0;border-left:0}
  .line-kpis .status{grid-column:1/-1;justify-self:start;margin-left:0}
  .flow{padding:18px 14px 16px}
  .process::after{display:none}
}
@media(max-width:480px){
  .line-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}
  .mode-note{margin:14px 14px 8px;padding:14px}
  .control-block{padding:6px 14px}
  .feedback{margin:8px 14px 14px}
}
</style>
