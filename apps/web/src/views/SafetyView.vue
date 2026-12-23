<script setup lang="ts">
import { computed, ref } from 'vue'
import { ChevronDown, Cpu, Flame, ListChecks, LockKeyhole, Power, Radio, RotateCcw, ShieldAlert, ShieldCheck, Siren, UserRound, Zap } from '@lucide/vue'
import LineSelector from '../components/LineSelector.vue'
import { commandErrorMessage } from '../services/api'
import { metricName, metricUnit, statusLabel, useFactoryStore } from '../stores/factory'
const store = useFactoryStore()
const pending = ref(''), feedback = ref('')
const controller = computed(() => store.safetyController)
const sensors = computed(() => store.safetyDevices.filter(device => device.deviceType !== 'SAFETY_PLC'))
const plcSections = [
  { title: '运行与联锁', description: '运行模式、事件与处置状态', keys: ['mode', 'safetyEvent', 'priority', 'interlockActive', 'manualResetRequired', 'cause'] },
  { title: '供电与安全保护', description: '电源状态与保护执行情况', keys: ['mainPower', 'upsActive', 'stateSaved', 'alarmHorn', 'fireExhaust', 'sprinkler', 'humanProtectionBypassable'] },
  { title: '工艺与指令', description: '工序放行、限速与指令反馈', keys: ['speedLimit', 'jogOnly', 'processInterlockBypass', 'manualNextDevice', 'processGate', 'manualCycleCount', 'lastCommand', 'lastCommandReason'] },
]
const plcGroups = computed(() => {
  const metrics = controller.value?.metrics || {}
  const known = new Set(plcSections.flatMap(section => section.keys))
  const groups = plcSections.map(section => ({ ...section, entries: section.keys.filter(key => key in metrics).map(key => [key, metrics[key]] as const) }))
  const additional = Object.entries(metrics).filter(([key]) => !known.has(key))
  if (additional.length) groups.push({ title: '其他参数', description: '设备上报的扩展字段', keys: [], entries: additional })
  return groups
})
const event = computed(() => String(controller.value?.metrics?.safetyEvent || 'NONE'))
const mode = computed(() => String(controller.value?.metrics?.mode || 'AUTO'))
const ack = computed(() => store.lastCommandAck(store.selectedLine))
const accountRole = localStorage.getItem('dt_role')
const role = ({ ADMIN: '系统管理员', MAINTAINER: '维护工程师', OPERATOR: '生产操作员' } as Record<string, string>)[accountRole || ''] || '访客'
const canManageSafety = accountRole === 'ADMIN' || accountRole === 'MAINTAINER'
const hasTelemetry = computed(() => store.connected && !!controller.value && controller.value.status !== 'OFFLINE')
const interlocked = computed(() => controller.value?.metrics?.interlockActive === true)
const selectedSensorType = ref('')
const selectedSensor = computed(() => sensors.value.find(device => device.deviceType === selectedSensorType.value)
  || sensors.value.find(device => device.status === 'ALARM') || sensors.value[0])
const sensorStatus = (status: string) => !store.connected ? '离线' : status === 'RUNNING' ? '正常' : statusLabel(status)
const mainPowerLabel = computed(() => {
  const value = controller.value?.metrics?.mainPower
  return !hasTelemetry.value || typeof value !== 'boolean' ? '未确认' : value ? '已接通' : '已切断'
})
const resetLabel = computed(() => {
  const value = controller.value?.metrics?.manualResetRequired
  return !hasTelemetry.value || typeof value !== 'boolean' ? '未确认' : value ? '待人工复位' : '无需复位'
})
const view = ref<'live' | 'drill'>('live')
const modes = [{ code: 'AUTO', label: '自动' }, { code: 'MANUAL', label: '手动' }, { code: 'MAINTENANCE', label: '检修' }]
const safetyActions = [
  { code: 'FOREIGN_OBJECT', label: '模拟异物', icon: ShieldAlert, danger: true },
  { code: 'HUMAN_INTRUSION', label: '模拟光栅', icon: UserRound, danger: true },
  { code: 'FIRE', label: '模拟火灾', icon: Siren, danger: true },
  { code: 'POWER_LOSS', label: '模拟失电', icon: Power },
  { code: 'VOLTAGE_SAG', label: '模拟电压骤降', icon: Zap },
  { code: 'LEAKAGE', label: '模拟漏电', icon: Zap },
]
const modeDetail = computed(() => ({
  AUTO: { title:'自动模式', speed:'100% 工艺速度', operation:'全线联动生产', interlock:'工艺联锁 + 人身安全保护', note:'启动后各工序按节拍自动运行，单点故障将停止整线。' },
  MANUAL: { title:'手动模式', speed:'最高 8% 低速点动', operation:'只能点动当前工艺允许的下一工序', interlock:'工艺顺序联锁 + 人身安全保护全部有效', note:'整线不能自动启动；必须按托盘上料→滚筒输送→铣削加工→机械臂取放→视觉复核顺序逐段确认，不能跳过或反向点动。' },
  MAINTENANCE: { title:'检修模式', speed:'最高 20% 检修限速', operation:'维护工程师单机检修点动', interlock:'可解除部分工艺联锁，人身保护不可旁路', note:'仅维护工程师或管理员可用；允许空载排障和机构测试，但急停、光栅、漏电、消防保护永久有效。' },
}[mode.value] || { title:mode.value, speed:'--', operation:'--', interlock:'--', note:'' }))
const eventLabel: Record<string,string> = { NONE:'安全系统正常', FOREIGN_OBJECT:'异物侵入', HUMAN_INTRUSION:'人员进入危险区', FIRE:'火灾联锁', POWER_LOSS:'市电失电', VOLTAGE_SAG:'电压骤降', LEAKAGE:'漏电保护' }
const sensorLabel: Record<string,string> = { PHOTOELECTRIC:'异物光电', PRESSURE:'皮带压力', METAL_DETECTOR:'金属探测', LIGHT_CURTAIN:'安全光栅', SMOKE:'烟感', HEAT:'温感', GAS:'可燃气体', POWER_MONITOR:'供电质量', LEAKAGE:'漏电保护', SAFETY_PLC:'安全PLC' }
async function command(name: string) {
  pending.value = name
  feedback.value = '正在下发安全控制指令'
  try {
    await store.command(store.selectedLine, name)
    feedback.value = '指令已发送，请查看设备回执和最新状态。'
  } catch (error) {
    feedback.value = commandErrorMessage(error, '安全指令发送失败，请检查安全联锁状态')
  } finally {
    pending.value = ''
  }
}
const enumLabels: Record<string,string> = { AUTO:'自动模式', MANUAL:'手动模式', MAINTENANCE:'检修模式', NONE:'无异常', P1:'P1·最高', P2:'P2·高', P3:'P3·中', P4:'P4·低', 'Type 4':'4级安全光栅' }
const readable = (value:any, key:string, type:string) => {
  if (value == null || value === '') return '—'
  if (typeof value === 'boolean') return value ? '是' : '否'
  if (key === 'manualNextDevice') return store.devices.find(device => device.deviceCode === value)?.deviceName || value
  return enumLabels[String(value)] || `${value}${metricUnit(key,type) ? ` ${metricUnit(key,type)}` : ''}`
}
</script>
<template>
  <div class="page safety-page">
    <header class="page-head safety-heading">
      <div>
        <h1>安全联锁</h1>
        <p>监测安全回路、处理模拟产线的联锁事件</p>
      </div>
      <div class="safety-heading-tools">
        <LineSelector />
        <div class="segmented safety-tabs" role="group" aria-label="安全联锁视图">
          <button type="button" :class="{ active: view === 'live' }" :aria-pressed="view === 'live'" @click="view = 'live'"><Radio />实时联锁</button>
          <button type="button" :class="{ active: view === 'drill' }" :aria-pressed="view === 'drill'" @click="view = 'drill'"><ListChecks />处置演练</button>
        </div>
      </div>
    </header>

    <template v-if="view === 'live'">
      <section class="panel safety-overview" :data-state="!hasTelemetry ? 'offline' : interlocked ? 'interlocked' : 'ready'" aria-label="安全状态总览">
        <div class="overview-state" aria-live="polite">
          <span class="overview-icon"><ShieldAlert v-if="!hasTelemetry || interlocked" /><ShieldCheck v-else /></span>
          <div>
            <p class="overview-label">安全 PLC <span v-if="controller?.deviceCode">{{ controller.deviceCode }}</span></p>
            <h2>{{ hasTelemetry ? (eventLabel[event] || event) : '安全 PLC 遥测不可用' }}</h2>
            <p class="overview-cause">{{ hasTelemetry ? (controller?.metrics?.cause || '安全控制器在线') : '等待安全 PLC 上报当前状态' }}</p>
          </div>
        </div>
        <dl class="overview-indicators">
          <div>
            <dt><LockKeyhole />联锁回路</dt>
            <dd class="interlock-reading">{{ hasTelemetry ? (interlocked ? '已锁定' : '待命') : '未确认' }}</dd>
          </div>
          <div>
            <dt><Power />主电源</dt>
            <dd>{{ mainPowerLabel }}</dd>
          </div>
          <div>
            <dt><RotateCcw />人工复位</dt>
            <dd>{{ resetLabel }}</dd>
          </div>
        </dl>
      </section>

      <div class="safety-workspace">
        <section class="panel operation-panel" aria-labelledby="operation-title">
          <div class="section-head"><h2 id="operation-title">联锁操作</h2><span class="count-label">{{ role }}</span></div>
          <div class="operation-body">
            <div class="operation-section">
              <h3>运行模式</h3>
              <div class="segmented mode-switch" role="group" aria-label="运行模式">
                <button
                  v-for="option in modes"
                  :key="option.code"
                  type="button"
                  :class="{ active: hasTelemetry && mode === option.code }"
                  :aria-pressed="hasTelemetry && mode === option.code"
                  :disabled="!hasTelemetry || !!pending || interlocked || (option.code === 'MAINTENANCE' && !canManageSafety)"
                  @click="command('MODE_' + option.code)"
                >{{ option.label }}</button>
              </div>
              <p v-if="hasTelemetry" class="mode-summary">{{ modeDetail.operation }} <span>{{ modeDetail.speed }}</span></p>
              <details v-if="hasTelemetry" class="mode-notes">
                <summary>查看模式限制</summary>
                <p>{{ modeDetail.interlock }}。{{ modeDetail.note }}</p>
              </details>
            </div>

            <div class="operation-section">
              <h3>模拟安全事件</h3>
              <div class="event-actions">
                <button
                  v-for="action in safetyActions"
                  :key="action.code"
                  type="button"
                  :class="['btn', { danger: action.danger }]"
                  :disabled="!hasTelemetry || !!pending || !canManageSafety"
                  @click="command(action.code)"
                ><component :is="action.icon" />{{ action.label }}</button>
              </div>
              <p class="quiet-text">{{ canManageSafety ? '触发后会停止模拟产线并进入联锁。' : '维护工程师或管理员可以触发事件。' }}</p>
            </div>

            <div class="operation-section recovery-section">
              <div><h3>联锁恢复</h3><p class="quiet-text">解除后，从生产线控制台重新启动。</p></div>
              <button
                type="button"
                class="btn primary"
                :disabled="!hasTelemetry || !!pending || !canManageSafety || !interlocked"
                @click="command('SAFETY_RESET')"
              ><RotateCcw />人工复位</button>
            </div>
            <div v-if="feedback || ack" class="command-feedback" aria-live="polite">
              <p v-if="feedback">{{ feedback }}</p>
              <b v-if="ack">{{ ack.command }} {{ ack.accepted ? '已执行' : '被拒绝' }}</b>
              <p v-if="ack">{{ ack.reason }}</p>
            </div>
          </div>
        </section>

        <section class="panel signal-panel" aria-labelledby="sensors-title">
          <div class="section-head">
            <h2 id="sensors-title">安全监测点</h2>
            <span class="count-label">{{ sensors.length }} 个点位</span>
          </div>
          <div v-if="selectedSensor" class="signal-body">
            <ul class="signal-list" aria-label="安全点位">
              <li v-for="device in sensors" :key="device.deviceType">
                <button
                  type="button"
                  class="signal-button"
                  :aria-pressed="selectedSensor.deviceType === device.deviceType"
                  @click="selectedSensorType = device.deviceType"
                >
                  <span class="signal-icon">
                    <Flame v-if="['SMOKE', 'HEAT', 'GAS'].includes(device.deviceType)" />
                    <Zap v-else-if="device.deviceType === 'POWER_MONITOR'" />
                    <LockKeyhole v-else-if="device.deviceType === 'LIGHT_CURTAIN' || device.deviceType === 'LEAKAGE'" />
                    <ShieldAlert v-else />
                  </span>
                  <span class="signal-name"><b>{{ sensorLabel[device.deviceType] || device.deviceName }}</b><small>{{ device.deviceCode }}</small></span>
                  <span :class="['signal-status', store.connected ? device.status : 'OFFLINE']">{{ sensorStatus(device.status) }}</span>
                </button>
              </li>
            </ul>
            <div class="signal-details" aria-live="polite">
              <header>
                <h3>{{ sensorLabel[selectedSensor.deviceType] || selectedSensor.deviceName }}</h3>
                <small>{{ !store.connected || selectedSensor.status === 'OFFLINE' ? '最近一次采样' : '当前采样' }}</small>
              </header>
              <dl v-if="Object.keys(selectedSensor.metrics).length" class="reading-grid">
                <div v-for="(value, key) in selectedSensor.metrics" :key="key">
                  <dt>{{ metricName(String(key)) }}</dt><dd>{{ readable(value, key, selectedSensor.deviceType) }}</dd>
                </div>
              </dl>
              <p v-else class="quiet-text">等待该点位上报参数</p>
            </div>
          </div>
          <div v-else class="empty"><span><b>等待传感设备接入</b>收到遥测后展示安全点位</span></div>
        </section>

        <div class="safety-reference">
          <details class="panel safety-disclosure">
            <summary><span><Cpu />安全 PLC 运行详情</span><ChevronDown /></summary>
            <div v-if="controller" class="plc-groups">
              <article v-for="group in plcGroups" :key="group.title" class="plc-group">
                <h3>{{ group.title }}</h3>
                <dl>
                  <div v-for="([key, value]) in group.entries" :key="key">
                    <dt>{{ metricName(key) }}</dt><dd>{{ readable(value, key, 'SAFETY_PLC') }}</dd>
                  </div>
                </dl>
                <p v-if="!group.entries.length" class="quiet-text">等待该组参数上报</p>
              </article>
            </div>
            <div v-else class="empty"><span>等待安全 PLC 遥测</span></div>
          </details>

          <details class="panel safety-disclosure">
            <summary><span><ListChecks />处置策略</span><ChevronDown /></summary>
            <dl class="strategy-list">
              <div><dt>P1 人身、火灾、漏电</dt><dd>紧急联锁停机，并按事件执行对应的保护动作。</dd></div>
              <div><dt>P2 异物或供电异常</dt><dd>联锁停机，供电异常时模拟保存状态及切换 UPS。</dd></div>
              <div><dt>复位与恢复</dt><dd>排除异常后人工复位，再由操作人员重新启动。</dd></div>
            </dl>
          </details>
        </div>


      </div>

    </template>

    <section v-else class="panel safety-drill" aria-labelledby="drill-title">
      <div class="section-head drill-heading">
        <div>
          <h2 id="drill-title">安全 PLC 处置演练</h2>
          <p>选择预设事件，检查处置与复位条件。演练操作不会改变模拟产线状态。</p>
        </div>
      </div>
      <iframe class="safety-console-frame" src="/gltf/safety-console/index.html?embed=1" title="安全 PLC 处置演练"></iframe>
    </section>
  </div>
</template>

<style scoped>
.safety-page {
  --surface-tint: color-mix(in srgb, var(--panel-raised) 58%, var(--panel));
  --signal-tint: color-mix(in srgb, var(--teal) 8%, var(--panel));
  --edge: color-mix(in srgb, var(--line) 86%, transparent);
}
.safety-page .safety-heading { margin-bottom: 20px; gap: 16px; }
.safety-heading-tools { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.mode-switch { display: inline-flex; align-items: center; }
.safety-tabs { display: inline-grid; grid-template-columns: repeat(2, minmax(0, 1fr)); inline-size: max-content; }
.safety-tabs button { display: inline-flex; align-items: center; justify-content: center; gap: 7px; padding-inline: 12px; white-space: nowrap; }
.safety-tabs button:active { transform: none; }
.safety-tabs svg { width: 15px; height: 15px; }

.safety-overview {
  --circuit: var(--green);
  display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); align-items: center;
  padding: 22px 24px; gap: 22px; border-inline-start: 3px solid var(--circuit);
  background: linear-gradient(105deg, color-mix(in srgb, var(--circuit) 9%, var(--panel)), var(--panel) 70%);
}
.safety-overview[data-state="interlocked"] { --circuit: var(--red); }
.safety-overview[data-state="offline"] { --circuit: var(--amber); }
.overview-state { display: flex; align-items: center; gap: 16px; min-width: 0; }
.overview-icon {
  display: grid; place-items: center; flex: 0 0 48px; height: 48px; border-radius: 11px;
  color: var(--circuit); background: color-mix(in srgb, var(--circuit) 11%, var(--panel));
  border: 1px solid color-mix(in srgb, var(--circuit) 31%, var(--panel));
}
.overview-icon svg { width: 25px; height: 25px; }
.overview-label, .overview-cause { margin: 0; font-size: 12px; color: var(--muted); }
.overview-label span { margin-left: 7px; color: var(--ink); font: 11px Consolas, monospace; }
.overview-state h2 { margin: 3px 0 5px; font-size: clamp(19px, 2vw, 25px); line-height: 1.35; color: var(--ink); }
.overview-indicators { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 0; }
.overview-indicators > div { min-width: 0; padding: 3px 12px; border-inline-start: 1px solid var(--edge); }
.overview-indicators dt { display: flex; align-items: center; gap: 5px; color: var(--muted); font-size: 11px; }
.overview-indicators svg { width: 13px; height: 13px; }
.overview-indicators dd { margin: 7px 0 0; color: var(--ink); font-size: 15px; font-weight: 650; overflow-wrap: anywhere; }
.overview-indicators .interlock-reading { color: var(--circuit); }

.safety-workspace { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(325px, 1fr); grid-template-areas: "signals operations" "reference operations"; grid-template-rows: auto 1fr; gap: 14px 16px; align-items: start; margin: 16px 0; }
.signal-panel { grid-area: signals; }
.operation-panel { grid-area: operations; }
.safety-reference { grid-area: reference; display: grid; gap: 8px; }
.section-head { min-height: 58px; padding: 13px 18px; border-bottom: 1px solid var(--edge); display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.section-head h2 { margin: 0; color: var(--ink); font-size: 15px; }
.count-label { color: var(--muted); font-size: 11px; }
.signal-body { min-width: 0; }
.signal-list { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; margin: 0; padding: 12px; list-style: none; }
.signal-button {
  display: grid; grid-template-columns: 26px minmax(0, 1fr) auto; align-items: center;
  gap: 8px; width: 100%; min-height: 48px; padding: 5px 7px; text-align: left;
  color: var(--ink); background: var(--surface-tint); border: 1px solid var(--edge); border-radius: 5px; cursor: pointer;
}
.signal-button:hover, .signal-button[aria-pressed="true"] { background: var(--signal-tint); border-color: var(--edge); }
.signal-button[aria-pressed="true"] { box-shadow: inset 2px 0 var(--teal); }
.signal-icon { display: grid; place-items: center; width: 26px; height: 26px; color: var(--teal); }
.signal-icon svg { width: 15px; height: 15px; }
.signal-name { display: grid; gap: 2px; min-width: 0; overflow-wrap: anywhere; }
.signal-name b { font-size: 12px; }
.signal-name small { color: var(--muted); font: 10px Consolas, monospace; }
.signal-status { display: inline-flex; gap: 4px; align-items: center; white-space: nowrap; color: var(--muted); font-size: 10px; }
.signal-status::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.signal-status.RUNNING { color: var(--green); }
.signal-status.ALARM, .signal-status.FAULT, .signal-status.INTERLOCK { color: var(--red); }
.signal-details { padding: 15px 17px; min-width: 0; border-top: 1px solid var(--edge); background: color-mix(in srgb, var(--panel-raised) 30%, var(--panel)); }
.signal-details header { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 4px 10px; }
.signal-details h3, .operation-section h3, .plc-group h3 { margin: 0; color: var(--ink); font-size: 13px; }
.signal-details header small { font-size: 11px; color: var(--muted); }
.reading-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin: 13px 0 0; }
.reading-grid > div { min-width: 0; padding: 10px; border: 1px solid var(--edge); border-radius: 6px; background: var(--panel); }
.reading-grid dt { font-size: 11px; color: var(--muted); }
.reading-grid dd { margin: 5px 0 0; font-size: 13px; color: var(--ink); font-weight: 600; overflow-wrap: anywhere; }

.operation-body { padding: 0 16px 14px; }
.operation-section { padding-block: 13px; }
.operation-section + .operation-section { border-top: 1px solid var(--edge); }
.mode-switch { margin-top: 8px; }
.mode-switch button { min-width: 58px; }
.mode-summary, .quiet-text, .mode-notes, .command-feedback p { margin: 7px 0 0; color: var(--muted); font-size: 11px; line-height: 1.6; }
.mode-summary span { color: var(--ink); margin-left: 4px; }
.mode-notes summary { cursor: pointer; color: var(--teal); }
.mode-notes p { margin-bottom: 0; }
.event-actions { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 7px; margin-top: 8px; }
.event-actions .btn { min-width: 0; justify-content: center; padding-inline: 5px; font-size: 11px; gap: 4px; white-space: nowrap; }
.event-actions svg, .recovery-section svg { width: 14px; height: 14px; }
.recovery-section { display: flex; flex-wrap: wrap; gap: 9px 14px; align-items: center; justify-content: space-between; }
.recovery-section .quiet-text { margin-top: 3px; }
.command-feedback { padding: 8px 10px; border-radius: 6px; border: 1px solid var(--edge); background: var(--surface-tint); overflow-wrap: anywhere; }
.command-feedback b { color: var(--ink); font-size: 11px; }
.command-feedback p { margin: 0; }

.safety-disclosure > summary {
  display: flex; justify-content: space-between; align-items: center; gap: 12px; min-height: 48px;
  padding: 10px 17px; list-style: none; color: var(--ink); font-size: 13px; font-weight: 600; cursor: pointer;
}
.safety-disclosure summary::-webkit-details-marker { display: none; }
.safety-disclosure summary span { display: inline-flex; align-items: center; gap: 8px; }
.safety-disclosure summary svg { width: 16px; height: 16px; color: var(--teal); }
.safety-disclosure[open] > summary { border-bottom: 1px solid var(--edge); }
.safety-disclosure[open] > summary > svg { transform: rotate(180deg); }
.plc-groups, .strategy-list { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin: 0; padding: 16px 18px; }
.plc-group dl { margin: 9px 0 0; }
.plc-group dl > div { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 3px 10px; padding: 7px 0; border-top: 1px solid var(--edge); }
.plc-group dt, .strategy-list dd { color: var(--muted); font-size: 12px; }
.plc-group dd, .strategy-list dd { margin: 0; overflow-wrap: anywhere; }
.plc-group dd, .strategy-list dt { color: var(--ink); font-size: 12px; font-weight: 600; }
.strategy-list dd { color: var(--muted); margin-top: 5px; }

.drill-heading p { margin: 5px 0 0; color: var(--muted); font-size: 12px; }
.safety-console-frame { display: block; width: 100%; height: clamp(480px, 72vh, 900px); border: 0; background: #0a1522; }
.safety-page :is(button, summary):focus-visible { outline: 2px solid var(--teal); outline-offset: 2px; }

@media (max-width: 1220px) {
  .signal-list { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .signal-button { grid-template-columns: minmax(0, 1fr) auto; gap: 5px; }
  .signal-icon { display: none; }
}
@media (max-width: 1000px) {
  .safety-workspace { grid-template-columns: minmax(0, 1fr); grid-template-areas: "operations" "signals" "reference"; }
  .safety-overview { grid-template-columns: minmax(0, 1fr); gap: 16px; padding: 16px; }
  .overview-indicators { padding-top: 12px; border-top: 1px solid var(--edge); }
  .overview-indicators > div:first-child { padding-inline-start: 0; border-inline-start: 0; }
}
@media (max-width: 570px) {
  .safety-page .safety-heading { align-items: flex-start; flex-direction: column; }
  .safety-heading-tools { gap: 8px; }
  .signal-details { padding-inline: 10px; }
  .signal-list { padding: 8px; }
  .plc-groups, .strategy-list { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 370px) {
  .event-actions, .reading-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .overview-indicators > div { padding-inline: 6px; }
  .overview-indicators svg { display: none; }
  .overview-indicators dd { font-size: 13px; }
}
</style>
