<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { Boxes, CircleStop, Flame, Play, RotateCcw, TriangleAlert, Wrench } from '@lucide/vue'
import LineSelector from '../components/LineSelector.vue'
import { commandErrorMessage } from '../services/api'
import { statusLabel, useFactoryStore } from '../stores/factory'
import { CONTINUOUS_PAGE_STAGES, CONTINUOUS_PROCESS_ORDER, FACTORY_MODEL_DEVICES, FACTORY_MODEL_VERSION, LOGISTICS_MODEL_CODES, equipmentMappingByDeviceCode, logisticsReadings, logisticsRuntime } from '../data/continuousFactory'
import './LinesView.layout.css'

const store = useFactoryStore()
const processOrder = (code: string) => {
  const index = (CONTINUOUS_PROCESS_ORDER as readonly string[]).indexOf(code)
  return index < 0 ? CONTINUOUS_PROCESS_ORDER.length : index
}
const flowDevices = computed(() => [...store.lineDevices].sort((left, right) => processOrder(left.deviceCode) - processOrder(right.deviceCode)))
const logistics = computed(() => logisticsReadings(store.connected
  ? logisticsRuntime(flowDevices.value.find(device => device.deviceCode === 'CONVEYOR_001'), store.lineStatus(store.selectedLine)) : undefined))
const logisticsDevices = FACTORY_MODEL_DEVICES.filter(device => LOGISTICS_MODEL_CODES.has(device.code))
const stages = computed(() => CONTINUOUS_PAGE_STAGES.map(stage => ({
  ...stage,
  modelName: FACTORY_MODEL_DEVICES.find(device => device.code === stage.modelCode)?.name,
  device: flowDevices.value.find(device => device.deviceCode === stage.code),
})))
const feedback = ref(''), pending = ref(''), selectedCode = ref(''), focusedStage = ref('feed')
const controller = computed(() => store.safetyController)
const mode = computed(() => String(controller.value?.metrics?.mode || 'AUTO'))
const selectedDevice = computed(() => store.lineDevices.find(device => device.deviceCode === selectedCode.value) || (selectedCode.value ? undefined : stages.value.find(stage => stage.device)?.device))
const selectedEquipmentMappings = computed(() => equipmentMappingByDeviceCode.get(selectedDevice.value?.deviceCode || '') || [])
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
  AUTO: { name: '自动模式', detail: '上料、输送、铣削、视觉复核与成品搬运按产线时钟联动。故障时整线停机并保留故障源。' },
  MANUAL: { name: '手动模式', detail: '操作员只能按连续制造顺序逐段低速点动，最高 8% 速度；不能跳过前置工序，不允许整线启动，所有工艺联锁和人身保护全部有效。' },
  MAINTENANCE: { name: '检修模式', detail: '维护工程师单机检修点动，最高 20% 速度；可解除部分工艺联锁，但急停、光栅、漏电和消防保护不可旁路。' },
}[mode.value] || { name: mode.value, detail: '' }))

watch(() => store.selectedLine, () => { selectedCode.value = ''; focusedStage.value = 'feed'; feedback.value = '' })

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
    <div class="page-head"><div><h1>连续制造控制台</h1><p>按连续工艺监测设备、诊断单点故障并执行联动处置</p></div><LineSelector/></div>
    <section class="line-banner panel"><div><span class="mono">{{ store.currentLine.displayCode }}</span><h2>{{ store.currentLine.name }}</h2><p>当前产品：{{ store.currentLine.product }}　·　当班：{{ store.currentLine.shift }}</p></div><div class="line-kpis"><div><span>实际产量</span><b>{{ store.lineMetrics(store.selectedLine).output }} 件</b></div><div><span>输送速度</span><b>{{ store.lineMetrics(store.selectedLine).speed }} m/s</b></div><div><span>电机温度</span><b>{{ store.lineMetrics(store.selectedLine).temperature }} °C</b></div><span :class="['status',store.lineStatus(store.selectedLine)]">{{ statusLabel(store.lineStatus(store.selectedLine)) }}</span></div></section>

    <section class="process panel">
      <div class="panel-head">
        <div><span class="eyebrow">PROCESS FLOW</span><h2>生产工序联动</h2></div>
        <span>{{ FACTORY_MODEL_VERSION }} 模型工序</span>
      </div>
      <div class="flow">
        <article v-for="stage in stages" :key="stage.id" :class="{ selected: focusedStage === stage.id }">
          <button v-if="stage.code" type="button" class="machine" :aria-pressed="focusedStage === stage.id" @click="focusedStage = stage.id; selectedCode = stage.code">
            <i :class="stage.device?.status || 'OFFLINE'"></i>
            <b>{{ stage.name }}</b><small>{{ stage.modelName }}</small>
          </button>
          <RouterLink v-else class="machine model-stage" :to="{ path: '/devices', query: { device: stage.modelCode } }">
            <b>{{ stage.name }}</b><small>{{ stage.modelName }}</small>
          </RouterLink>
          <span :class="['status', stage.device?.status || 'OFFLINE']">{{ stage.code
            ? (stage.device ? statusLabel(stage.device.status) : '等待遥测')
            : (logistics[stage.modelCode]?.phase || '等待仿真数据') }}</span>
          <RouterLink class="stage-model-link" :to="{ path: '/twin', query: { device: stage.modelCode } }">三维定位</RouterLink>
        </article>
      </div>
    </section>

    <section class="control-area">
      <div class="panel control-panel"><div class="panel-head"><h2><Wrench/>生产控制台</h2><span>{{ modeInfo.name }}</span></div><div class="mode-note"><b>{{ modeInfo.name }}</b><p>{{ modeInfo.detail }}</p><small v-if="mode==='MANUAL'">当前允许点动：{{ manualNextName || '等待安全 PLC' }}<span v-if="manualCycleCount"> · 已完成 {{ manualCycleCount }} 轮</span></small><small v-else-if="mode==='MAINTENANCE'">检修规则：可选择任意无故障设备点动</small></div><div class="control-block"><label>整线控制</label><div><button class="btn primary" :disabled="!!pending||mode!=='AUTO'||faults.length>0||store.lineStatus(store.selectedLine)==='RUNNING'" @click="lineControl('START')"><Play/>启动整线</button><button class="btn" :disabled="!!pending||store.lineStatus(store.selectedLine)==='STOPPED'" @click="lineControl('STOP')"><CircleStop/>停止整线</button><button class="btn" :disabled="!!pending||!faults.length" @click="lineControl('RESET')"><RotateCcw/>全部复位</button></div></div><div class="control-block device-control"><label for="control-device">单机控制 · 模拟设备</label>
        <select id="control-device" class="select" :value="selectedDevice?.deviceCode || ''" @change="selectedCode = ($event.target as HTMLSelectElement).value">
          <option value="" disabled>请选择有遥测的设备</option>
          <option v-for="device in flowDevices" :key="device.deviceCode" :value="device.deviceCode">{{ device.deviceName }} · {{ device.deviceCode }}</option>
        </select><b>{{ selectedDevice?.deviceName || '请选择设备' }} <small>{{ selectedDevice?.deviceCode }}</small></b><span v-if="selectedEquipmentMappings.length" class="model-mapping">模型工位：{{ selectedEquipmentMappings.map(item => item.modelLabel).join(' / ') }} · 业务推断映射</span><div><button class="btn danger" :disabled="!!pending||!selectedDevice||selectedDevice.status==='FAULT'" @click="deviceControl('INJECT_FAULT')"><TriangleAlert/>注入单机故障</button><button class="btn" :disabled="!!pending||selectedDevice?.status!=='FAULT'" @click="deviceControl('CLEAR_FAULT')"><RotateCcw/>复位该设备</button><button class="btn" :disabled="!!pending||!jogAllowed||selectedDevice?.status==='FAULT'" @click="deviceControl('JOG')"><Play/>{{ mode==='MAINTENANCE' ? '检修点动' : '顺序点动' }}</button><button class="btn danger" :disabled="!!pending||selectedDevice?.deviceType!=='MOTOR'||selectedDevice?.metrics?.overheatActive===true" @click="deviceControl('OVERHEAT')"><Flame/>模拟过热</button><button class="btn" :disabled="!!pending||selectedDevice?.metrics?.overheatActive!==true" @click="deviceControl('COOL_DOWN')"><RotateCcw/>降温</button></div></div><p class="feedback">{{ feedback || '故障注入后仅故障设备标记为故障，其余工序按当前模式联动停机' }}<b v-if="ack">最近指令 {{ ack.command }}：{{ ack.accepted ? '已执行' : '被拒绝' }} · {{ ack.reason }}</b></p></div>
    </section>

    <section class="logistics-panel panel" aria-labelledby="logistics-title">
      <div class="panel-head"><h2 id="logistics-title"><Boxes/>成品物流</h2><span>产线仿真</span></div>
      <div class="logistics-grid">
        <article v-for="device in logisticsDevices" :key="device.code">
          <b>{{ device.name }}</b>
          <span>{{ logistics[device.code]?.phase || '等待仿真数据' }}</span>
          <small v-for="metric in logistics[device.code]?.metrics" :key="metric.label">{{ metric.label }} {{ metric.value }}</small>
          <div>
            <RouterLink :to="{ path: '/devices', query: { device: device.code } }">设备数据</RouterLink>
            <RouterLink :to="{ path: '/twin', query: { device: device.code } }">三维定位</RouterLink>
          </div>
        </article>
      </div>
    </section>
  </div>
</template>

<style scoped>
.line-banner{padding:23px 24px;display:flex;justify-content:space-between;align-items:center;border-left:3px solid var(--teal);background:linear-gradient(100deg,rgba(39,215,199,.08),#0d1a28 45%);overflow:hidden}.line-banner::before{content:"LINE CONTROL";position:absolute;right:22px;bottom:5px;font:700 34px Consolas;color:rgba(107,151,174,.045);letter-spacing:3px}.line-banner h2{margin:7px 0;font-size:21px;color:#e9f4fa}.line-banner p{font-size:11px;color:var(--muted);margin:0}.line-kpis{display:flex;align-items:center;gap:32px;position:relative}.line-kpis div span,.line-kpis div b{display:block}.line-kpis div span{font-size:9px;color:var(--muted)}.line-kpis div b{font:600 14px Consolas;margin-top:7px;color:#d5e8f2;font-variant-numeric:tabular-nums}.process{margin-top:16px}.flow{padding:28px 22px;display:flex;align-items:center;overflow:auto}.flow article{min-width:132px;text-align:center;cursor:pointer;padding:7px;border:1px solid transparent;border-radius:2px;transition:.18s}.flow article:hover{background:rgba(39,215,199,.035)}.flow article.selected{border-color:rgba(39,215,199,.55);background:rgba(39,215,199,.07);box-shadow:0 0 20px rgba(39,215,199,.06)}.step{display:block;color:#4e728a;font:10px Consolas;margin-bottom:9px;letter-spacing:1px}.machine{position:relative;min-height:88px;padding:20px 9px;border:1px solid #29445a;background:linear-gradient(145deg,#14263a,#0b1724);border-radius:2px;box-shadow:inset 0 1px rgba(255,255,255,.025)}.machine::after{content:"";position:absolute;left:10px;right:10px;bottom:7px;height:2px;background:linear-gradient(90deg,transparent,#25485f,transparent)}.machine i{width:6px;height:6px;border-radius:50%;background:#637b8e;position:absolute;top:9px;right:9px}.machine i.RUNNING{background:var(--green);box-shadow:0 0 8px rgba(56,214,159,.6)}.machine i.STOPPED{background:var(--amber)}.machine i.MAINTENANCE{background:var(--blue)}.machine i.FAULT,.machine i.ALARM,.machine i.INTERLOCK{background:var(--red);box-shadow:0 0 8px rgba(255,102,119,.5)}.machine b,.machine small{display:block}.machine b{font-size:12px;color:#d7e7f0}.machine small{font:8px Consolas;color:#65879e;margin-top:8px}.flow .status{margin-top:11px}.connector{min-width:37px;display:flex;align-items:center;color:#38657e}.connector i{height:1px;flex:1;background:#294b62}.connector span{font-size:18px;color:var(--teal)}.control-area{margin-top:16px}.panel-head h2{display:flex;align-items:center;gap:7px}.panel-head h2 svg{width:17px;color:var(--teal)}.control-panel{min-width:0}.mode-note{margin:16px 18px 8px;padding:14px;background:#0a1926;border-left:2px solid var(--teal)}.mode-note b{font-size:12px;color:#d8e9f2}.mode-note p{font-size:10px;color:var(--muted);line-height:1.65;margin:6px 0 0}.mode-note small{display:block;margin-top:8px;color:#6f95ac}.control-block{padding:10px 18px}.control-block label{display:block;font-size:9px;color:var(--muted);margin-bottom:9px;letter-spacing:.6px}.control-block>div{display:flex;gap:8px;flex-wrap:wrap}.control-block .btn svg{width:15px}.device-control{border-top:1px solid var(--line)}.device-control>b{display:block;font-size:12px;margin-bottom:11px}.device-control small{font:9px Consolas;color:var(--muted);margin-left:5px}.feedback{font-size:10px;color:#7897ab;background:#091522;border:1px solid #1b3145;padding:11px;margin:8px 18px 18px}.line-kpis .status{white-space:nowrap}@media(max-width:800px){.line-banner{display:block}.line-kpis{margin-top:20px;gap:17px;flex-wrap:wrap}.flow{padding-inline:12px}.control-panel{min-width:0}.line-banner::before{display:none}}
.model-mapping{display:block;margin:7px 0 0;font-size:10px;line-height:1.5;color:#75a8bf}
button.machine{width:100%;color:inherit;cursor:pointer;text-align:center;font:inherit}
@media(min-width:1200px){.flow article{flex:1 1 0}}
button.machine:focus-visible,.stage-model-link:focus-visible{outline:2px solid var(--teal);outline-offset:3px}
.stage-model-link{display:block;margin-top:9px;color:var(--teal);font-size:11px}
.device-control .select{width:100%;margin-bottom:8px}
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:8px;padding:16px;align-items:stretch;overflow:visible}
.flow article{min-width:0}
.model-stage{display:block;color:inherit;text-decoration:none}
.logistics-panel{margin-top:16px}
.logistics-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;padding:14px 16px}
.logistics-grid article{display:flex;flex-direction:column;gap:6px;padding:12px;border:1px solid var(--line)}
.logistics-grid article>span,.logistics-grid small{color:var(--muted)}
.logistics-grid article>div{display:flex;flex-wrap:wrap;gap:12px;margin-top:4px}
.logistics-grid a{color:var(--teal);font-size:11px}
</style>
