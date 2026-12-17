<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { Activity, AlertTriangle, ArrowRight, ArrowUpRight, Boxes, Camera, ChartNoAxesCombined, Factory, Focus, Gauge, ScanLine, ShieldCheck, Workflow } from '@lucide/vue'
import EChart from '../components/EChart.vue'
import { statusLabel, useFactoryStore } from '../stores/factory'
import { useProductionHistory } from '../services/productionHistory'
import { CONTINUOUS_PAGE_STAGES } from '../data/continuousFactory'
import { useTwinBridge } from '../composables/useTwinBridge'
import { theme } from '../composables/useTheme'

const store = useFactoryStore()
const history = useProductionHistory()
const previewFrame = ref<HTMLIFrameElement>()
const sceneReady = ref(false)
const warehouseCapacity = ref(0)
const focusedModel = ref<string>()
type WarehouseReadout = { phase: string; stored: number; received: number; filling: number }
const previewCycle = ref<{ stage: string; station: string; time: number; duration: number; warehouse?: WarehouseReadout }>()
const activeStage = computed(() => {
  if (!store.connected || !previewCycle.value) return undefined
  const { station, stage } = previewCycle.value
  return station === 'conveyor' && stage === '回送输送' ? 'return'
    : ({ feeder: 'feed', conveyor: 'conveyor', machining: 'machining', inspection: 'inspection', warehouse: 'warehouse' } as Record<string, string>)[station]
})
const cycleProgress = computed(() => previewCycle.value
  ? Math.max(0, Math.min(100, previewCycle.value.time / previewCycle.value.duration * 100))
  : 0)

function receivePreviewMessage(event: MessageEvent) {
  if (event.origin !== location.origin || event.source !== previewFrame.value?.contentWindow) return
  const data = event.data
  if (data?.type === 'continuous-twin-ready') {
    sceneReady.value = true
    warehouseCapacity.value = Number.isInteger(data.warehouseCapacity) ? data.warehouseCapacity : 0
  }
  if (data?.type === 'twin-vision-focus') focusedModel.value = 'VISION_001'
  if (data?.type === 'twin-cycle' && typeof data.stage === 'string' && typeof data.station === 'string' &&
      Number.isFinite(data.time) && Number.isFinite(data.duration) && data.duration > 0) {
    const warehouse = data.warehouse
    previewCycle.value = { stage: data.stage, station: data.station, time: data.time, duration: data.duration,
      warehouse: warehouse && typeof warehouse.phase === 'string' && Number.isFinite(warehouse.stored) && Number.isFinite(warehouse.received) && Number.isFinite(warehouse.filling) ? warehouse : undefined }
  }
}
onMounted(() => window.addEventListener('message', receivePreviewMessage))
onBeforeUnmount(() => window.removeEventListener('message', receivePreviewMessage))
watch(() => store.connected, connected => { if (!connected) previewCycle.value = undefined })

const status = computed(() => store.lineStatus(store.selectedLine))
useTwinBridge(previewFrame, computed(() => store.devices), computed(() => store.connected), status)

function sendPreviewTheme() {
  previewFrame.value?.contentWindow?.postMessage({ type: 'twin-theme', theme: theme.value }, location.origin)
}
watch(theme, sendPreviewTheme)

function focusDevice(device?: string) {
  if (!sceneReady.value) return
  focusedModel.value = device
  if (device && matchMedia('(max-width: 1160px)').matches) {
    previewFrame.value?.scrollIntoView({ block: 'nearest' })
  }
  previewFrame.value?.contentWindow?.postMessage({ type: 'twin-overview-focus', device }, location.origin)
}

const hasTelemetry = computed(() => !store.usingFallback && Object.keys(store.telemetry).length > 0)
const output = computed(() => hasTelemetry.value
  ? Number(store.lineMetrics(store.selectedLine).output).toLocaleString('zh-CN')
  : '—')
const onlineCount = computed(() => store.devices.filter(device => store.telemetry[device.deviceCode] && device.status !== 'OFFLINE').length)
const conveyorSpeed = computed(() => {
  const conveyor = store.devices.find(device => device.deviceCode === 'CONVEYOR_001')
  const speed = conveyor?.metrics.speed
  return store.connected && conveyor?.status !== 'OFFLINE' && typeof speed === 'number' && Number.isFinite(speed)
    ? speed.toFixed(2) : '—'
})
const oee = computed(() => hasTelemetry.value && store.passRate !== null && store.performanceRate !== null ? store.oeeRate : null)
const measurements = computed(() => [
  { label: '一次检验合格率', value: store.passRate?.toFixed(2) ?? '—', meter: store.passRate, icon: ShieldCheck, color: 'quality' },
  { label: '设备在线率', value: hasTelemetry.value ? store.onlineRate.toFixed(1) : '—', meter: hasTelemetry.value ? store.onlineRate : null, icon: Activity, color: 'online' },
])
const stageIcons = [Boxes, ArrowRight, Factory, ArrowRight, ScanLine]
const stages = computed(() => CONTINUOUS_PAGE_STAGES.filter(stage => stage.code).map((stage, index) => ({
  ...stage,
  icon: stageIcons[index],
  status: store.devices.find(device => device.deviceCode === stage.code)?.status ?? 'OFFLINE',
})))
const freshness = computed(() => {
  const latest = Math.max(0, ...Object.values(store.telemetry).map(sample => Date.parse(sample.timestamp) || 0))
  return latest ? new Date(latest).toLocaleTimeString('zh-CN', { hour12: false }) : '—'
})
const chartPalette = computed(() => theme.value === 'light'
  ? { text: '#385271', grid: '#a7bbd6', line: '#235add', area: '#275eed3b' }
  : { text: '#acc3e0', grid: '#2d4468', line: '#64ebf6', area: '#497ffa55' })
const outputOption = computed(() => ({
  __height: 190,
  grid: { left: 63, right: 20, top: 18, bottom: 32 },
  tooltip: { trigger: 'axis', valueFormatter: (value: unknown) => `${Number(value).toLocaleString()} 件` },
  xAxis: { type: 'time', axisLabel: { color: chartPalette.value.text, fontSize: 10 }, axisLine: { lineStyle: { color: chartPalette.value.grid } }, splitLine: { show: false } },
  yAxis: { type: 'value', scale: true, axisLabel: { color: chartPalette.value.text, fontSize: 10 }, splitLine: { lineStyle: { color: chartPalette.value.grid, type: 'dashed' } } },
  series: [{
    name: '出料累计计数', type: 'line', showSymbol: false, connectNulls: false,
    data: history.points.value.flatMap((point, index, points) =>
      index && point.time - points[index - 1].time > 8000
        ? [[point.time - 1, null], [point.time, point.count]]
        : [[point.time, point.count]]),
    lineStyle: { color: chartPalette.value.line, width: 2 },
    itemStyle: { color: chartPalette.value.line },
    areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [
      { offset: 0, color: chartPalette.value.area }, { offset: 1, color: 'transparent' },
    ] } },
  }],
}))
</script>

<template>
  <div class="page operations-overview">
    <header class="overview-head">
      <div class="overview-title">
        <Factory aria-hidden="true" />
        <div><h1>生产总览</h1><p>{{ store.currentLine.name }}</p></div>
      </div>
      <div class="overview-actions">
        <div class="updated">
          <i class="live-dot" :class="{ muted: !store.connected }" aria-hidden="true"></i>
          <span>{{ store.connected ? '最近遥测' : '遥测未连接' }} <b>{{ freshness }}</b></span>
        </div>
        <RouterLink v-if="store.alarms.length" to="/alarms" class="header-alarm"><AlertTriangle aria-hidden="true" />{{ store.alarms.length }} 条待处理</RouterLink>
        <RouterLink to="/twin" class="twin-entry">进入三维工作台 <ArrowUpRight aria-hidden="true" /></RouterLink>
      </div>
    </header>

    <div class="overview-deck">
      <section class="production-workspace overview-module" aria-labelledby="production-workspace-title">
        <header class="module-heading">
          <h2 id="production-workspace-title"><Camera aria-hidden="true" />产线三维现场</h2>
          <span v-if="store.connected && hasTelemetry" :class="['status', status]">{{ statusLabel(status) }}</span>
          <span v-else class="scene-uncertain">等待遥测</span>
        </header>
        <div class="continuous-preview">
          <iframe ref="previewFrame" src="/continuous-factory-web/v43.html?embed=1&amp;monitor=1" title="连续制造线三维预览" @load="sendPreviewTheme"></iframe>
          <button class="camera-home" :disabled="!sceneReady" type="button" @click="focusDevice()"><Focus aria-hidden="true" />整线视角</button>
        </div>
        <div class="cycle-readout">
          <div class="cycle-stage">
            <Activity aria-hidden="true" />
            <div><span>当前工序</span><strong>{{ previewCycle?.stage ?? '等待产线数据' }}</strong></div>
          </div>
          <div class="cycle-track" role="progressbar" aria-label="生产周期进度" :aria-valuenow="previewCycle ? Math.round(cycleProgress) : undefined">
            <i :style="{ width: cycleProgress + '%' }"></i>
          </div>
          <div class="cycle-time">
            <span>周期进度</span>
            <strong v-if="previewCycle">{{ previewCycle.time.toFixed(1) }} <small>/ {{ previewCycle.duration.toFixed(1) }} s</small></strong>
            <strong v-else>—</strong>
          </div>
        </div>
      </section>

      <section class="overview-instruments overview-module" aria-labelledby="production-instruments-title">
        <header class="module-heading"><h2 id="production-instruments-title"><Gauge aria-hidden="true" />生产指标</h2></header>
        <div class="output-readout">
          <span><Boxes aria-hidden="true" />累计产量</span>
          <strong>{{ output }} <small v-if="output !== '—'">件</small></strong>
          <small>整线出料计数（模拟器）</small>
        </div>
        <div class="efficiency">
          <div class="efficiency-dial" :style="{ '--value': (oee ?? 0) + '%' }">
            <div><strong>{{ oee?.toFixed(1) ?? '—' }}<small v-if="oee !== null">%</small></strong></div>
          </div>
          <b>设备综合效率</b>
          <small>开动率 × 性能 × 质量（估算）</small>
        </div>
        <div class="overview-measurements">
          <div v-for="item in measurements" :key="item.label" class="measurement" :class="item.color">
            <div><span><component :is="item.icon" aria-hidden="true" />{{ item.label }}</span><strong>{{ item.value }}<small v-if="item.value !== '—'">%</small></strong></div>
            <div class="metric-meter" aria-hidden="true"><i :style="{ width: (item.meter ?? 0) + '%' }"></i></div>
            <small v-if="item.color === 'online' && hasTelemetry">{{ onlineCount }} / {{ store.devices.length }} 台设备在线</small>
          </div>
        </div>
      </section>

      <section class="process-ribbon overview-module" aria-labelledby="production-stages-title">
        <header class="module-heading"><h2 id="production-stages-title"><Workflow aria-hidden="true" />工序状态</h2></header>
        <ol class="process-stages">
          <li v-for="(stage, index) in stages" :key="stage.id" :data-active="stage.id === activeStage || undefined">
            <button type="button" class="stage-focus" :disabled="!sceneReady" :aria-pressed="stage.modelCode === focusedModel" :aria-current="stage.id === activeStage ? 'step' : undefined" @click="focusDevice(stage.modelCode)">
              <span class="stage-icon"><component :is="stage.icon" aria-hidden="true" /></span>
              <span class="stage-detail"><b>{{ stage.name }}</b><small><i :class="stage.status"></i>{{ store.connected && hasTelemetry ? statusLabel(stage.status) : '等待遥测' }}</small></span>
              <span class="stage-order">{{ String(index + 1).padStart(2, '0') }}</span>
            </button>
            <RouterLink class="stage-link" :to="{ path: '/twin', query: { device: stage.modelCode } }" :aria-label="'在三维工作台查看' + stage.name" :title="'在三维工作台查看' + stage.name"><ArrowUpRight aria-hidden="true" /></RouterLink>
          </li>
        </ol>
        <div v-if="warehouseCapacity" class="warehouse-readout" :data-active="activeStage === 'warehouse' || undefined">
          <button type="button" class="stage-focus" :aria-pressed="focusedModel === 'WAREHOUSE_001'" @click="focusDevice('WAREHOUSE_001')">
            <span class="stage-icon"><Boxes aria-hidden="true" /></span><span class="stage-detail"><b>成品仓库</b><small>{{ previewCycle?.warehouse ? previewCycle.warehouse.phase + ' · ' + previewCycle.warehouse.filling + ' / 9 件' : '等待产线数据' }}</small></span>
            <b v-if="previewCycle?.warehouse">{{ previewCycle.warehouse.stored }} / {{ warehouseCapacity }} 盘</b>
          </button>
          <RouterLink class="stage-link" :to="{ path: '/twin', query: { device: 'WAREHOUSE_001' } }" aria-label="在三维工作台查看成品仓库"><ArrowUpRight aria-hidden="true" /></RouterLink>
        </div>
        <div class="conveyor-readout"><span>滚筒输送速度</span><strong>{{ conveyorSpeed }} <small v-if="conveyorSpeed !== '—'">m/s</small></strong></div>
        <RouterLink to="/alarms" class="alarm-readout" :class="{ 'has-alarms': store.alarms.length }">
          <AlertTriangle aria-hidden="true" />
          <span><b>{{ store.alarms.length }} 条待处理告警</b><small v-if="store.alarms.length">{{ store.alarms[0]?.title }}</small></span>
          <ArrowUpRight aria-hidden="true" />
        </RouterLink>
      </section>
    </div>

    <div class="overview-bottom">
      <section class="trend-panel overview-module" aria-labelledby="production-trend-title">
        <header class="module-heading">
          <h2 id="production-trend-title"><ChartNoAxesCombined aria-hidden="true" />出料累计趋势</h2>
          <RouterLink class="text-link" to="/analytics">统计分析 <ArrowUpRight aria-hidden="true" /></RouterLink>
        </header>
        <EChart v-if="history.points.value.length > 1" :option="outputOption" history />
        <div v-else class="empty"><span><b>{{ history.loading.value ? '读取历史采样中' : '等待连续采样' }}</b>收到出料数据后显示趋势</span></div>
        <p class="chart-footnote">{{ history.error.value || '断线时段显示为断点。模拟器重启后，累计计数可能归零。' }}</p>
      </section>
      <section class="activity-panel overview-module" aria-labelledby="production-activity-title">
        <header class="module-heading">
          <h2 id="production-activity-title"><Activity aria-hidden="true" />运行动态</h2>
          <span class="health-summary">设备健康指数 <b>{{ hasTelemetry ? store.healthScore : '—' }}<small v-if="hasTelemetry">/100</small></b></span>
        </header>
        <div class="activity-list">
          <div v-for="event in store.events.slice(0, 5)" :key="event.id"><i :class="event.type"></i><span>{{ event.text }}</span><time>{{ event.time }}</time></div>
          <div v-if="!store.events.length" class="empty"><span><b>暂无状态变化</b>{{ store.connected ? '持续监听设备运行事件' : '正在连接数据总线' }}</span></div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped src="./OverviewView.css"></style>
