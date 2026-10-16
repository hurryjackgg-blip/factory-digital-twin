<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { CircleStop, Flame, Play, RotateCcw, TriangleAlert, Wrench } from '@lucide/vue'
import LineSelector from '../components/LineSelector.vue'
import { commandErrorMessage } from '../services/api'
import { deviceNames, metricName, metricUnit, statusLabel, useFactoryStore } from '../stores/factory'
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

    <section class="process panel"><div class="panel-head"><div><span class="eyebrow">PROCESS FLOW</span><h2>生产工序联动</h2></div><span>点击设备查看监测和单机控制</span></div><div class="flow"><template v-for="(device,index) in store.lineDevices" :key="device.deviceCode"><article :class="{selected:selectedDevice?.deviceCode===device.deviceCode}" @click="selectedCode=device.deviceCode"><span class="step">{{ String(index+1).padStart(2,'0') }}</span><div class="machine"><i :class="device.status"></i><b>{{ device.deviceName || deviceNames[device.deviceType] }}</b><small>{{ device.deviceCode }}</small></div><span :class="['status',device.status]">{{ statusLabel(device.status) }}</span></article><div v-if="index<store.lineDevices.length-1" class="connector"><i></i><span>›</span></div></template><div v-if="!store.lineDevices.length" class="empty">等待设备数据</div></div></section>

    <section class="control-area">
      <div class="panel control-panel"><div class="panel-head"><h2><Wrench/>生产控制台</h2><span>{{ modeInfo.name }}</span></div><div class="mode-note"><b>{{ modeInfo.name }}</b><p>{{ modeInfo.detail }}</p><small v-if="mode==='MANUAL'">当前允许点动：{{ manualNextName || '等待安全 PLC' }}<span v-if="manualCycleCount"> · 已完成 {{ manualCycleCount }} 轮</span></small><small v-else-if="mode==='MAINTENANCE'">检修规则：可选择任意无故障设备点动</small></div><div class="control-block"><label>整线控制</label><div><button class="btn primary" :disabled="!!pending||mode!=='AUTO'||faults.length>0||store.lineStatus(store.selectedLine)==='RUNNING'" @click="lineControl('START')"><Play/>启动整线</button><button class="btn" :disabled="!!pending||store.lineStatus(store.selectedLine)==='STOPPED'" @click="lineControl('STOP')"><CircleStop/>停止整线</button><button class="btn" :disabled="!!pending||!faults.length" @click="lineControl('RESET')"><RotateCcw/>全部复位</button></div></div><div class="control-block device-control"><label>选中工序</label><b>{{ selectedDevice?.deviceName || '请选择设备' }} <small>{{ selectedDevice?.deviceCode }}</small></b><div><button class="btn danger" :disabled="!!pending||!selectedDevice||selectedDevice.status==='FAULT'" @click="deviceControl('INJECT_FAULT')"><TriangleAlert/>注入单机故障</button><button class="btn" :disabled="!!pending||selectedDevice?.status!=='FAULT'" @click="deviceControl('CLEAR_FAULT')"><RotateCcw/>复位该设备</button><button class="btn" :disabled="!!pending||!jogAllowed||selectedDevice?.status==='FAULT'" @click="deviceControl('JOG')"><Play/>{{ mode==='MAINTENANCE' ? '检修点动' : '顺序点动' }}</button><button class="btn danger" :disabled="!!pending||selectedDevice?.deviceType!=='MOTOR'||selectedDevice?.metrics?.overheatActive===true" @click="deviceControl('OVERHEAT')"><Flame/>模拟过热</button><button class="btn" :disabled="!!pending||selectedDevice?.metrics?.overheatActive!==true" @click="deviceControl('COOL_DOWN')"><RotateCcw/>降温</button></div></div><p class="feedback">{{ feedback || '故障注入后仅故障设备标记为故障，其余工序按当前模式联动停机' }}<b v-if="ack">最近指令 {{ ack.command }}：{{ ack.accepted ? '已执行' : '被拒绝' }} · {{ ack.reason }}</b></p></div>
    </section>

    <section class="panel telemetry-panel"><div class="panel-head"><h2>关键指标</h2><span>实时遥测</span></div><div class="telemetry-mini"><template v-for="device in store.lineDevices" :key="device.deviceCode"><div v-for="(value,key) in device.metrics" v-show="!['mode','faultSource','lineInterlocked'].includes(String(key))" :key="device.deviceCode+key"><span>{{ device.deviceName }} · {{ metricName(String(key)) }}</span><b>{{ key==='detected'?(value?'有物料':'无物料'):value }} <small>{{ metricUnit(String(key),device.deviceType) }}</small></b></div></template></div></section>
  </div>
</template>

<style scoped>
.line-banner{padding:20px 22px;display:flex;justify-content:space-between;align-items:center;border-left:4px solid var(--teal)}.line-banner h2{margin:5px 0;font-size:20px}.line-banner p{font-size:11px;color:var(--muted);margin:0}.line-kpis{display:flex;align-items:center;gap:32px}.line-kpis div span,.line-kpis div b{display:block}.line-kpis div span{font-size:9px;color:var(--muted)}.line-kpis div b{font-size:14px;margin-top:5px}.process{margin-top:14px}.flow{padding:25px 20px;display:flex;align-items:center;overflow:auto}.flow article{min-width:126px;text-align:center;cursor:pointer;padding:5px;border:1px solid transparent;border-radius:5px}.flow article.selected{border-color:var(--teal);background:#f1f9f8}.step{display:block;color:#94a3aa;font:10px Consolas;margin-bottom:8px}.machine{position:relative;min-height:82px;padding:17px 8px;border:1px solid #d6e0e4;background:#f8fafb;border-radius:5px}.machine i{width:7px;height:7px;border-radius:50%;background:#aab7bd}.machine i{position:absolute;top:8px;right:8px}.machine i.RUNNING{background:var(--green)}.machine i.FAULT{background:var(--red)}.machine b,.machine small{display:block}.machine b{font-size:12px}.machine small{font:9px Consolas;color:#778991;margin-top:7px}.flow .status{margin-top:10px}.connector{min-width:35px;display:flex;align-items:center;color:#7f999d}.connector i{height:1px;flex:1;background:#a8babc}.connector span{font-size:17px}.control-area{margin-top:16px}.panel-head h2{display:flex;align-items:center;gap:7px}.panel-head h2 svg{width:17px}.control-panel{min-width:0}.mode-note{margin:16px 18px 8px;padding:12px;background:#eef7f6;border-left:3px solid var(--teal)}.mode-note b{font-size:12px}.mode-note p{font-size:10px;color:var(--muted);line-height:1.55;margin:5px 0 0}.control-block{padding:10px 18px}.control-block label{display:block;font-size:9px;color:var(--muted);margin-bottom:8px}.control-block>div{display:flex;gap:7px;flex-wrap:wrap}.control-block .btn svg{width:15px}.device-control{border-top:1px solid var(--line)}.device-control>b{display:block;font-size:12px;margin-bottom:10px}.device-control small{font:9px Consolas;color:var(--muted);margin-left:5px}.feedback{font-size:10px;color:var(--muted);background:#f4f7f8;padding:10px;margin:8px 18px 18px}.telemetry-panel{margin-top:14px}.telemetry-mini{display:grid;grid-template-columns:repeat(4,1fr);padding:8px 18px}.telemetry-mini>div{padding:11px 8px;border-bottom:1px solid #edf1f3}.telemetry-mini span,.telemetry-mini b{display:block}.telemetry-mini span{font-size:9px;color:var(--muted)}.telemetry-mini b{font-size:13px;margin-top:4px}.telemetry-mini small{font-size:9px;color:var(--muted)}
@media(max-width:1100px){.telemetry-mini{grid-template-columns:repeat(3,1fr)}}@media(max-width:800px){.line-banner{display:block}.line-kpis{margin-top:20px;gap:17px;flex-wrap:wrap}.flow{padding-inline:12px}.control-panel{min-width:0}}
</style>

<style scoped>
.line-kpis div b { font-variant-numeric: tabular-nums; transition: color .28s ease, opacity .28s ease; }
.line-kpis .status { white-space: nowrap; transition: color .28s ease, background-color .28s ease, border-color .28s ease; }
.line-kpis .status::before { transition: background-color .28s ease, box-shadow .28s ease; }
</style>
