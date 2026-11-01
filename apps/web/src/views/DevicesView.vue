<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Activity, RefreshCw, Search, SlidersHorizontal, TrendingDown, TrendingUp } from '@lucide/vue'
import EChart from '../components/EChart.vue'
import { api } from '../services/api'
import { isDynamicMetric, lines, metricName, metricUnit, statusLabel, useFactoryStore } from '../stores/factory'

type HistoryRow = { id: number; deviceCode: string; status: string; payload: string; collectedAt: string }
type HistoryPoint = { timestamp: string; status: string; metrics: Record<string, any> }

const store = useFactoryStore()
const route = useRoute()
const keyword = ref(''), line = ref('ALL'), status = ref('ALL'), selectedCode = ref(''), selectedMetric = ref('')
const historyLoading = ref(false), historyError = ref(''), historical = ref<HistoryPoint[]>([])

const selectedSources = computed(() => lines.find(item => item.code === line.value)?.sourceLines || [line.value])
const filtered = computed(() => store.devices.filter(device =>
  (line.value === 'ALL' || selectedSources.value.includes(device.lineCode)) &&
  (status.value === 'ALL' || device.status === status.value) &&
  `${device.deviceName}${device.deviceCode}${device.deviceType}`.toLowerCase().includes(keyword.value.toLowerCase())
))
const selectedDevice = computed(() => store.devices.find(device => device.deviceCode === selectedCode.value))
const selectedLineName = computed(() => {
  const device = selectedDevice.value
  return device ? lines.find(item => item.sourceLines.includes(device.lineCode))?.name || device.lineCode : ''
})

function parsePayload(payload: string): Record<string, any> {
  try { return JSON.parse(payload) } catch { return {} }
}
function parseTime(value: string) {
  const trimmed = String(value || '').trim()
  if (!trimmed) return 0
  let candidate = trimmed.replace(' ', 'T')
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?$/.test(candidate)) candidate += '+08:00'
  const ms = Date.parse(candidate)
  return Number.isNaN(ms) ? 0 : ms
}
function formatTime(value: string) {
  const ms = parseTime(value)
  return ms ? new Date(ms).toLocaleTimeString('zh-CN', { hour12: false }) : value || '--'
}
function formatNumber(value: any) {
  const number = Number(value)
  if (!Number.isFinite(number)) return '--'
  return number.toLocaleString('zh-CN', { maximumFractionDigits: Math.abs(number) >= 100 ? 1 : 3 })
}
function metricText(value: any, key: string, deviceType?: string) {
  const unit = metricUnit(key, deviceType)
  return `${formatNumber(value)}${unit ? ` ${unit}` : ''}`
}
function dynamicEntries(device: any): [string, number][] {
  return Object.entries(device?.metrics || {}).filter(([key, value]) => isDynamicMetric(key, value)) as [string, number][]
}

const filteredDynamicKeys = computed(() => {
  const keys = new Set<string>()
  for (const point of historyPoints.value) {
    for (const [key, value] of Object.entries(point.metrics || {})) {
      if (isDynamicMetric(key, value)) keys.add(key)
    }
  }
  return [...keys].filter(key => {
    if (key === 'productCount') return true
    const values = historyPoints.value.map(point => point.metrics[key]).filter((value): value is number => typeof value === 'number')
    return values.length < 2 || new Set(values.map(value => value.toFixed(3))).size > 1
  })
})
const liveHistory = computed(() => selectedCode.value ? (store.telemetryHistory[selectedCode.value] || []) : [])
const historyPoints = computed<HistoryPoint[]>(() => {
  const merged = new Map<number, HistoryPoint>()
  const add = (point: HistoryPoint) => {
    const time = parseTime(point.timestamp)
    if (time) merged.set(Math.round(time / 1000), { ...point, timestamp: String(point.timestamp) })
  }
  historical.value.forEach(add)
  liveHistory.value.forEach(add)
  return [...merged.entries()].sort((left, right) => left[0] - right[0]).map(([, point]) => point).slice(-120)
})
const seriesPoints = computed(() => selectedMetric.value
  ? historyPoints.value.filter(point => typeof point.metrics[selectedMetric.value] === 'number')
  : [])
const comparison = computed(() => {
  const points = seriesPoints.value
  const latest = points[points.length - 1]
  const previous = points[points.length - 2]
  const value = Number(latest?.metrics[selectedMetric.value])
  const previousValue = Number(previous?.metrics[selectedMetric.value])
  const delta = Number.isFinite(value) && Number.isFinite(previousValue) ? value - previousValue : null
  const percent = delta != null && previousValue !== 0 ? delta / Math.abs(previousValue) * 100 : null
  return { value, previousValue, delta, percent, latestTime: latest?.timestamp || '', previousTime: previous?.timestamp || '' }
})
const changeDirection = computed(() => comparison.value.delta == null ? '' : comparison.value.delta > 0 ? 'up' : comparison.value.delta < 0 ? 'down' : '')
const changeText = computed(() => {
  const delta = comparison.value.delta
  if (delta == null) return '--'
  const unit = metricUnit(selectedMetric.value, selectedDevice.value?.deviceType)
  return `${delta > 0 ? '+' : ''}${formatNumber(delta)}${unit ? ` ${unit}` : ''}`
})
const percentText = computed(() => comparison.value.percent == null ? '暂无可比数据' : `${comparison.value.percent > 0 ? '+' : ''}${comparison.value.percent.toFixed(2)}%`)
const historySource = computed(() => historical.value.length
  ? (liveHistory.value.length ? '历史库 + 实时采样' : '历史数据库')
  : '本次会话实时采样')
const chartableKeys = filteredDynamicKeys
const chartOption = computed(() => {
  const key = selectedMetric.value
  const points = seriesPoints.value
  const color = '#27d7c7'
  return {
    __height: 290,
    animationDuration: 400,
    grid: { left: 52, right: 22, top: 24, bottom: 36 },
    tooltip: { trigger: 'axis', backgroundColor: '#0c1a28', borderColor: '#2a526a', textStyle: { color: '#dcebf3' }, valueFormatter: (value: any) => metricText(value, key, selectedDevice.value?.deviceType) },
    xAxis: { type: 'category', boundaryGap: false, data: points.map(point => formatTime(point.timestamp)), axisTick: { show: false }, axisLine: { lineStyle: { color: '#29445a' } }, axisLabel: { color: '#7694a9', fontSize: 9, hideOverlap: true } },
    yAxis: { type: 'value', scale: true, splitLine: { lineStyle: { color: '#182d40' } }, axisLabel: { color: '#7694a9', fontSize: 9 } },
    series: [{
      name: metricName(key), type: 'line', smooth: true, symbol: 'circle', symbolSize: 5, showSymbol: points.length < 28,
      data: points.map(point => Number(point.metrics[key])),
      lineStyle: { width: 2, color }, itemStyle: { color },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: '#27d7c745' }, { offset: 1, color: '#27d7c700' }] } }
    }]
  }
})

async function loadHistory(deviceCode = selectedCode.value) {
  if (!deviceCode) return
  historyLoading.value = true
  historyError.value = ''
  try {
    const response = await api.get(`/api/telemetry/${encodeURIComponent(deviceCode)}`, { params: { limit: 120 } })
    if (selectedCode.value !== deviceCode) return
    historical.value = (response.data as HistoryRow[]).map(row => ({ timestamp: row.collectedAt, status: row.status, metrics: parsePayload(row.payload) }))
  } catch {
    if (selectedCode.value === deviceCode) {
      historical.value = []
      historyError.value = '历史数据库暂不可用，当前使用本次会话收到的实时采样'
    }
  } finally {
    if (selectedCode.value === deviceCode) historyLoading.value = false
  }
}
function selectDevice(deviceCode: string) { selectedCode.value = deviceCode }
function mainMetric(device: any) {
  const entries = dynamicEntries(device)
  if (!entries.length) return '等待动态遥测'
  return entries.slice(0, 2).map(([key, value]) => `${metricName(key)} ${metricText(value, key, device.deviceType)}`).join(' · ')
}

watch(filtered, devices => {
  if (!devices.length) { selectedCode.value = ''; return }
  if (!selectedCode.value || !devices.some(device => device.deviceCode === selectedCode.value)) selectedCode.value = devices.find(device => device.deviceCode === route.query.device)?.deviceCode || devices[0].deviceCode
}, { immediate: true })
watch(selectedCode, code => {
  selectedMetric.value = ''
  historical.value = []
  historyError.value = ''
  if (code) loadHistory(code)
}, { immediate: true })
watch(chartableKeys, keys => {
  if (!keys.includes(selectedMetric.value)) selectedMetric.value = keys[0] || ''
}, { immediate: true })
</script>
<template>
  <div class="page">
    <div class="page-head"><div><h1>设备实时数据</h1><p>选择设备查看实时值、上一时刻对比和历史趋势</p></div><span class="tag">设备总数 {{ store.devices.length }}</span></div>

    <section class="panel data-panel">
      <div class="filters">
        <div class="search"><Search/><input v-model="keyword" placeholder="搜索设备名称、编号或类型"></div>
        <select v-model="line" class="select"><option value="ALL">全部生产线</option><option v-for="item in lines" :key="item.code" :value="item.code">{{ item.name }}</option></select>
        <select v-model="status" class="select"><option value="ALL">全部状态</option><option value="RUNNING">运行中</option><option value="STOPPED">已停止</option><option value="FAULT">故障</option><option value="OFFLINE">离线</option></select>
        <span class="filter-count"><SlidersHorizontal/>共 {{ filtered.length }} 条结果</span>
      </div>
      <div class="table-hint"><Activity/>点击设备行查看动态指标历史曲线；状态、模式、布尔量等静态字段已过滤</div>
      <div class="table-wrap">
        <table class="data-table">
          <thead><tr><th>设备</th><th>设备类型</th><th>所属生产线</th><th>实时状态</th><th>动态指标</th><th>最后更新</th></tr></thead>
          <tbody><tr v-for="device in filtered" :key="device.deviceCode" :class="{selected:selectedCode===device.deviceCode}" tabindex="0" @click="selectDevice(device.deviceCode)" @keydown.enter="selectDevice(device.deviceCode)">
            <td><b>{{ device.deviceName }}</b><small class="mono">{{ device.deviceCode }}</small></td>
            <td><span class="tag">{{ device.deviceType }}</span></td>
            <td>{{ lines.find(item=>item.sourceLines.includes(device.lineCode))?.name || device.lineCode }}</td>
            <td><span :class="['status',device.status]">{{ statusLabel(device.status) }}</span></td>
            <td>{{ mainMetric(device) }}</td>
            <td>{{ device.timestamp?formatTime(device.timestamp):'--' }}</td>
          </tr></tbody>
        </table>
        <div v-if="!filtered.length" class="empty"><span><b>没有符合条件的设备</b>请调整筛选条件</span></div>
      </div>
    </section>

    <section v-if="selectedDevice" class="panel history-panel">
      <header class="history-head">
        <div><span class="eyebrow">DYNAMIC TELEMETRY HISTORY</span><h2>{{ selectedDevice.deviceName }} · 趋势对比</h2><p><span class="mono">{{ selectedDevice.deviceCode }}</span> · {{ selectedLineName }} · {{ statusLabel(selectedDevice.status) }}</p></div>
        <div class="history-tools"><span class="source-tag"><Activity/>{{ historySource }}</span><button class="btn" :disabled="historyLoading" @click="loadHistory()"><RefreshCw :class="{spinning:historyLoading}"/>刷新历史</button></div>
      </header>
      <div class="metric-tabs">
        <button v-for="key in chartableKeys" :key="key" :class="{active:selectedMetric===key}" @click="selectedMetric=key"><span>{{ metricName(key) }}</span><small>{{ metricUnit(key,selectedDevice.deviceType) || '数值' }}</small></button>
        <span v-if="!chartableKeys.length" class="no-metrics">暂无可绘制的动态数值指标</span>
      </div>
      <div class="history-body">
        <div class="compare-grid">
          <div><span>当前时刻</span><b>{{ metricText(comparison.value,selectedMetric,selectedDevice.deviceType) }}</b><small>{{ formatTime(comparison.latestTime) }}</small></div>
          <div><span>上一时刻</span><b>{{ metricText(comparison.previousValue,selectedMetric,selectedDevice.deviceType) }}</b><small>{{ formatTime(comparison.previousTime) }}</small></div>
          <div :class="['change-card',changeDirection]"><span>时段变化</span><b><TrendingUp v-if="changeDirection==='up'"/><TrendingDown v-else-if="changeDirection==='down'"/>{{ changeText }}</b><small>{{ percentText }}</small></div>
          <div><span>历史范围</span><b>{{ historyPoints.length ? `${formatNumber(Math.min(...seriesPoints.map(point=>Number(point.metrics[selectedMetric]))))} - ${formatNumber(Math.max(...seriesPoints.map(point=>Number(point.metrics[selectedMetric]))))}` : '--' }}</b><small>最近 {{ historyPoints.length }} 个采样点</small></div>
        </div>
        <EChart v-if="seriesPoints.length" :option="chartOption"/>
        <div v-else class="empty chart-empty"><span><b>等待遥测数据</b>设备开始上报后可查看历史曲线</span></div>
        <p v-if="historyError" class="history-warning">{{ historyError }}</p>
      </div>
      <footer class="history-note">展示最近 120 个采样点，曲线按时间从左到右；当前值、上一时刻和变化量会自动对比。</footer>
    </section>
  </div>
</template>
<style scoped>
.data-panel{overflow:hidden}.filters{min-height:68px;padding:14px 17px;display:flex;align-items:center;gap:11px;border-bottom:1px solid var(--line);background:rgba(7,17,28,.28)}.search{height:38px;min-width:280px;display:flex;align-items:center;border:1px solid #2a455b;border-radius:2px;background:#0a1623;padding:0 11px}.search:focus-within{border-color:var(--teal);box-shadow:0 0 0 3px rgba(39,215,199,.05)}.search svg{width:16px;color:#5f839a}.search input{border:0;outline:0;padding-left:9px;width:100%;font-size:11px;background:transparent;color:var(--ink)}.filter-count{margin-left:auto;display:flex;gap:6px;align-items:center;font-size:10px;color:var(--muted)}.filter-count svg{width:14px;color:var(--teal)}.table-hint{height:38px;padding:0 17px;display:flex;align-items:center;gap:7px;border-bottom:1px solid #1a2e40;background:#0a1623;color:#68899f;font-size:10px}.table-hint svg{width:14px;color:var(--teal)}.data-table tbody tr{cursor:pointer}.data-table tbody tr.selected td{background:rgba(39,215,199,.075);color:#d7e9f2}.data-table tbody tr.selected td:first-child{box-shadow:inset 3px 0 var(--teal)}.data-table td:first-child b,.data-table td:first-child small{display:block}.data-table td:first-child b{font-size:12px;margin-bottom:5px;color:#d5e5ee}.history-panel{margin-top:16px;overflow:hidden}.history-head{padding:20px 22px;display:flex;align-items:center;justify-content:space-between;gap:16px;border-bottom:1px solid var(--line);background:linear-gradient(90deg,rgba(39,215,199,.04),transparent)}.history-head h2{font-size:17px;margin:5px 0;color:#e1edf4}.history-head p{font-size:10px;color:var(--muted);margin:0}.history-tools{display:flex;align-items:center;gap:10px}.history-tools .btn svg{width:15px}.source-tag{display:flex;align-items:center;gap:6px;color:var(--teal);font-size:10px}.source-tag svg{width:13px}.spinning{animation:spin .8s linear infinite}.metric-tabs{display:flex;align-items:stretch;gap:9px;flex-wrap:wrap;padding:15px 21px;background:#0a1623;border-bottom:1px solid var(--line)}.metric-tabs button{min-width:90px;padding:9px 11px;border:1px solid #29445a;border-radius:2px;background:#101f30;text-align:left;cursor:pointer;color:#b8cedb}.metric-tabs button.active{border-color:var(--teal);background:rgba(39,215,199,.09);box-shadow:inset 0 -2px var(--teal)}.metric-tabs span,.metric-tabs small{display:block}.metric-tabs span{font-size:10px;color:inherit}.metric-tabs small{font-size:8px;color:var(--muted);margin-top:5px}.no-metrics{align-self:center;font-size:10px;color:var(--muted)}.history-body{padding:20px 22px 8px}.compare-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:11px;margin-bottom:14px}.compare-grid>div{padding:14px;border:1px solid #213a4f;background:linear-gradient(135deg,#102033,#0b1724)}.compare-grid span,.compare-grid b,.compare-grid small{display:block}.compare-grid span{font-size:9px;color:var(--muted);letter-spacing:.4px}.compare-grid b{font:600 17px Consolas;margin-top:7px;display:flex;align-items:center;gap:5px;color:#dcebf3}.compare-grid b svg{width:15px}.compare-grid small{font-size:9px;color:#5f8197;margin-top:6px}.change-card.up b{color:var(--amber)}.change-card.down b{color:var(--blue)}.chart-empty{min-height:240px}.history-warning{margin:9px 0 0;padding:10px 12px;background:rgba(240,185,87,.08);border:1px solid rgba(240,185,87,.2);color:var(--amber);font-size:10px}.history-note{margin:0;padding:12px 21px;border-top:1px solid #1a2e40;background:#091522;color:#5e7e94;font-size:9px}@keyframes spin{to{transform:rotate(360deg)}}@media(max-width:900px){.compare-grid{grid-template-columns:1fr 1fr}}@media(max-width:750px){.filters{align-items:stretch;flex-direction:column}.search{min-width:0}.filter-count{margin-left:0}.history-head{align-items:flex-start;flex-direction:column}.history-tools{width:100%;justify-content:space-between}.data-table{min-width:850px}}@media(max-width:480px){.compare-grid{grid-template-columns:1fr}.history-body{padding-inline:13px}.metric-tabs{padding-inline:13px}}
</style>
