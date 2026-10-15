<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Activity, CircleStop, Flame, Gauge, Play, RotateCcw, ShieldCheck, TriangleAlert, Wrench } from '@lucide/vue'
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
const runningCount = computed(() => store.lineDevices.filter(device => device.status === 'RUNNING').length)
const modeInfo = computed(() => ({
  AUTO: { name: '自动模式', detail: '压印与分拣包装两段工序按节拍联动；任一设备故障时整线停机，保留唯一故障源。' },
  MANUAL: { name: '手动模式', detail: '操作员只能按生产顺序逐段低速点动，最高 8% 速度；不能跳过前置工序，不允许整线启动，所有工艺联锁和人身保护全部有效。' },
  MAINTENANCE: { name: '检修模式', detail: '维护工程师单机检修点动，最高 20% 速度；可解除部分工艺联锁，但急停、光栅、漏电和消防保护不可旁路。' },
}[mode.value] || { name: mode.value, detail: '' }))
const responseText = computed(() => faults.value.length
  ? `已定位 ${faults.value.map(item => item.deviceName).join('、')}；自动停止物料输送，故障已报送告警中心，等待维护复位。`
  : '各工序遥测正常，状态、温度、电流和节拍持续监测中。')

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

const metricValue = (device: any) => {
  const entries = Object.entries(device.metrics || {}).filter(([key]) => !['mode', 'faultSource', 'lineInterlocked'].includes(key))
  if (!entries.length) return '等待数据'
  const [key, value] = entries[0]
  return `${metricName(key)} ${typeof value === 'boolean' ? (value ? '是' : '否') : value}${metricUnit(key, device.deviceType)}`
}
</script>

<template>
  <div class="page">
    <div class="page-head"><div><h1>生产线监控</h1><p>按工序监测整线设备、诊断单点故障并执行联动处置</p></div><LineSelector/></div>
    <section class="line-banner panel"><div><span class="mono">{{ store.currentLine.displayCode }}</span><h2>{{ store.currentLine.name }}</h2><p>当前产品：{{ store.currentLine.product }}　·　当班：{{ store.currentLine.shift }}</p></div><div class="line-kpis"><div><span>实际产量</span><b>{{ store.lineMetrics(store.selectedLine).output }} 件</b></div><div><span>输送速度</span><b>{{ store.lineMetrics(store.selectedLine).speed }} m/s</b></div><div><span>电机温度</span><b>{{ store.lineMetrics(store.selectedLine).temperature }} °C</b></div><span :class="['status',store.lineStatus(store.selectedLine)]">{{ statusLabel(store.lineStatus(store.selectedLine)) }}</span></div></section>

    <section class="process panel"><div class="panel-head"><div><span class="eyebrow">PROCESS FLOW</span><h2>生产工序联动</h2></div><span>点击设备查看监测和单机控制</span></div><div class="flow"><template v-for="(device,index) in store.lineDevices" :key="device.deviceCode"><article :class="{selected:selectedDevice?.deviceCode===device.deviceCode}" @click="selectedCode=device.deviceCode"><span class="step">{{ String(index+1).padStart(2,'0') }}</span><div class="machine"><i :class="device.status"></i><b>{{ device.deviceName || deviceNames[device.deviceType] }}</b><small>{{ device.deviceCode }}</small></div><span :class="['status',device.status]">{{ statusLabel(device.status) }}</span></article><div v-if="index<store.lineDevices.length-1" class="connector"><i></i><span>›</span></div></template><div v-if="!store.lineDevices.length" class="empty">等待设备数据</div></div></section>

    <section class="monitor-grid">
      <div class="panel monitor-panel"><div class="panel-head"><h2><Activity/>实时监测与联动处置</h2><span>{{ store.connected ? 'MQTT / WebSocket 实时在线' : '数据链路重连中' }}</span></div><div class="monitor-summary"><div><Gauge/><span>在线工序<b>{{ store.lineDevices.length }} / {{ store.lineDevices.length }}</b></span></div><div><ShieldCheck/><span>正在运行<b>{{ runningCount }} 道</b></span></div><div :class="{alarm:faults.length}"><TriangleAlert/><span>故障源<b>{{ faults.length }} 处</b></span></div></div><div class="response" :class="{alarm:faults.length}"><b>{{ faults.length ? '自动处置已触发' : '监控规则正常' }}</b><p>{{ responseText }}</p></div><div class="watch-list"><button v-for="device in store.lineDevices" :key="device.deviceCode" :class="{active:selectedDevice?.deviceCode===device.deviceCode,fault:device.status==='FAULT'}" @click="selectedCode=device.deviceCode"><i :class="device.status"></i><span><b>{{ device.deviceName }}</b><small>{{ metricValue(device) }} · {{ device.timestamp ? new Date(device.timestamp).toLocaleTimeString('zh-CN',{hour12:false}) : '--' }}</small></span></button></div></div>

      <div class="panel control-panel"><div class="panel-head"><h2><Wrench/>生产控制台</h2><span>{{ modeInfo.name }}</span></div><div class="mode-note"><b>{{ modeInfo.name }}</b><p>{{ modeInfo.detail }}</p><small v-if="mode==='MANUAL'">当前允许点动：{{ manualNextName || '等待安全 PLC' }}<span v-if="manualCycleCount"> · 已完成 {{ manualCycleCount }} 轮</span></small><small v-else-if="mode==='MAINTENANCE'">检修规则：可选择任意无故障设备点动</small></div><div class="control-block"><label>整线控制</label><div><button class="btn primary" :disabled="!!pending||mode!=='AUTO'||faults.length>0||store.lineStatus(store.selectedLine)==='RUNNING'" @click="lineControl('START')"><Play/>启动整线</button><button class="btn" :disabled="!!pending||store.lineStatus(store.selectedLine)==='STOPPED'" @click="lineControl('STOP')"><CircleStop/>停止整线</button><button class="btn" :disabled="!!pending||!faults.length" @click="lineControl('RESET')"><RotateCcw/>全部复位</button></div></div><div class="control-block device-control"><label>选中工序</label><b>{{ selectedDevice?.deviceName || '请选择设备' }} <small>{{ selectedDevice?.deviceCode }}</small></b><div><button class="btn danger" :disabled="!!pending||!selectedDevice||selectedDevice.status==='FAULT'" @click="deviceControl('INJECT_FAULT')"><TriangleAlert/>注入单机故障</button><button class="btn" :disabled="!!pending||selectedDevice?.status!=='FAULT'" @click="deviceControl('CLEAR_FAULT')"><RotateCcw/>复位该设备</button><button class="btn" :disabled="!!pending||!jogAllowed||selectedDevice?.status==='FAULT'" @click="deviceControl('JOG')"><Play/>{{ mode==='MAINTENANCE' ? '检修点动' : '顺序点动' }}</button><button class="btn danger" :disabled="!!pending||selectedDevice?.deviceType!=='MOTOR'||selectedDevice?.metrics?.overheatActive===true" @click="deviceControl('OVERHEAT')"><Flame/>模拟过热</button><button class="btn" :disabled="!!pending||selectedDevice?.metrics?.overheatActive!==true" @click="deviceControl('COOL_DOWN')"><RotateCcw/>降温</button></div></div><p class="feedback">{{ feedback || '故障注入后仅故障设备标记为故障，其余工序按当前模式联动停机' }}<b v-if="ack">最近指令 {{ ack.command }}：{{ ack.accepted ? '已执行' : '被拒绝' }} · {{ ack.reason }}</b></p></div>
    </section>

    <section class="panel telemetry-panel"><div class="panel-head"><h2>关键指标</h2><span>实时遥测</span></div><div class="telemetry-mini"><template v-for="device in store.lineDevices" :key="device.deviceCode"><div v-for="(value,key) in device.metrics" v-show="!['mode','faultSource','lineInterlocked'].includes(String(key))" :key="device.deviceCode+key"><span>{{ device.deviceName }} · {{ metricName(String(key)) }}</span><b>{{ key==='detected'?(value?'有物料':'无物料'):value }} <small>{{ metricUnit(String(key),device.deviceType) }}</small></b></div></template></div></section>
  </div>
</template>

<style scoped>
.line-banner{padding:20px 22px;display:flex;justify-content:space-between;align-items:center;border-left:4px solid var(--teal)}.line-banner h2{margin:5px 0;font-size:20px}.line-banner p{font-size:11px;color:var(--muted);margin:0}.line-kpis{display:flex;align-items:center;gap:32px}.line-kpis div span,.line-kpis div b{display:block}.line-kpis div span{font-size:9px;color:var(--muted)}.line-kpis div b{font-size:14px;margin-top:5px}.process{margin-top:14px}.flow{padding:25px 20px;display:flex;align-items:center;overflow:auto}.flow article{min-width:126px;text-align:center;cursor:pointer;padding:5px;border:1px solid transparent;border-radius:5px}.flow article.selected{border-color:var(--teal);background:#f1f9f8}.step{display:block;color:#94a3aa;font:10px Consolas;margin-bottom:8px}.machine{position:relative;min-height:82px;padding:17px 8px;border:1px solid #d6e0e4;background:#f8fafb;border-radius:5px}.machine i,.watch-list i{width:7px;height:7px;border-radius:50%;background:#aab7bd}.machine i{position:absolute;top:8px;right:8px}.machine i.RUNNING,.watch-list i.RUNNING{background:var(--green)}.machine i.FAULT,.watch-list i.FAULT{background:var(--red)}.machine b,.machine small{display:block}.machine b{font-size:12px}.machine small{font:9px Consolas;color:#778991;margin-top:7px}.flow .status{margin-top:10px}.connector{min-width:35px;display:flex;align-items:center;color:#7f999d}.connector i{height:1px;flex:1;background:#a8babc}.connector span{font-size:17px}.monitor-grid{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(360px,.8fr);gap:14px;margin-top:14px}.panel-head h2{display:flex;align-items:center;gap:7px}.panel-head h2 svg{width:17px}.monitor-summary{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;padding:16px 18px 10px}.monitor-summary>div{display:flex;gap:10px;align-items:center;padding:12px;background:#f5f8f9;border-left:3px solid var(--teal)}.monitor-summary>div.alarm{border-left-color:var(--red);background:#fff5f5}.monitor-summary svg{width:18px;color:var(--teal)}.monitor-summary span,.monitor-summary b{display:block}.monitor-summary span{font-size:9px;color:var(--muted)}.monitor-summary b{font-size:14px;color:var(--text);margin-top:3px}.response{margin:0 18px 10px;padding:11px 13px;background:#f2f8f7;border:1px solid #dcecea}.response.alarm{background:#fff4f4;border-color:#f1cccc}.response b{font-size:11px}.response p{margin:4px 0 0;font-size:10px;color:var(--muted);line-height:1.5}.watch-list{display:grid;grid-template-columns:1fr 1fr;padding:0 18px 16px;gap:7px}.watch-list button{display:flex;align-items:center;gap:9px;text-align:left;border:1px solid var(--line);background:#fff;padding:9px;cursor:pointer;border-radius:4px}.watch-list button.active{border-color:var(--teal);background:#f4faf9}.watch-list button.fault{border-color:#efb9b9}.watch-list span,.watch-list b,.watch-list small{display:block;min-width:0}.watch-list b{font-size:10px}.watch-list small{font-size:9px;color:var(--muted);margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.control-panel{min-width:0}.mode-note{margin:16px 18px 8px;padding:12px;background:#eef7f6;border-left:3px solid var(--teal)}.mode-note b{font-size:12px}.mode-note p{font-size:10px;color:var(--muted);line-height:1.55;margin:5px 0 0}.control-block{padding:10px 18px}.control-block label{display:block;font-size:9px;color:var(--muted);margin-bottom:8px}.control-block>div{display:flex;gap:7px;flex-wrap:wrap}.control-block .btn svg{width:15px}.device-control{border-top:1px solid var(--line)}.device-control>b{display:block;font-size:12px;margin-bottom:10px}.device-control small{font:9px Consolas;color:var(--muted);margin-left:5px}.feedback{font-size:10px;color:var(--muted);background:#f4f7f8;padding:10px;margin:8px 18px 18px}.telemetry-panel{margin-top:14px}.telemetry-mini{display:grid;grid-template-columns:repeat(4,1fr);padding:8px 18px}.telemetry-mini>div{padding:11px 8px;border-bottom:1px solid #edf1f3}.telemetry-mini span,.telemetry-mini b{display:block}.telemetry-mini span{font-size:9px;color:var(--muted)}.telemetry-mini b{font-size:13px;margin-top:4px}.telemetry-mini small{font-size:9px;color:var(--muted)}
@media(max-width:1100px){.monitor-grid{grid-template-columns:1fr}.telemetry-mini{grid-template-columns:repeat(3,1fr)}}@media(max-width:800px){.line-banner{display:block}.line-kpis{margin-top:20px;gap:17px;flex-wrap:wrap}.flow{padding-inline:12px}.monitor-summary{grid-template-columns:1fr}.watch-list,.telemetry-mini{grid-template-columns:1fr}.control-panel{min-width:0}}
</style>
