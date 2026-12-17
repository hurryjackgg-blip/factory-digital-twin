<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { Activity, RefreshCw, Search, SlidersHorizontal, TrendingDown, TrendingUp } from '@lucide/vue'
import EChart from '../components/EChart.vue'
import { api } from '../services/api'
import { isDynamicMetric, lines, metricName, metricUnit, statusLabel, useFactoryStore, type DeviceView } from '../stores/factory'
import { FACTORY_MODEL_DEVICES, FACTORY_MODEL_VERSION, LOGISTICS_MODEL_CODES, hasModelTelemetry, logisticsReadings, logisticsRuntime } from '../data/continuousFactory'

type HistoryRow = { id: number; deviceCode: string; status: string; payload: string; collectedAt: string }
type HistoryPoint = { timestamp: string; status: string; metrics: Record<string, any> }

const store = useFactoryStore()
const route = useRoute()
const keyword = ref(''), line = ref('ALL'), status = ref('ALL'), selectedCode = ref(''), selectedMetric = ref('')
const scope = ref('model')
const historyLoading = ref(false), historyError = ref(''), historical = ref<HistoryPoint[]>([])
const lastHistoryRefresh = ref<number>()
const page = ref(1), pageSize = ref(matchMedia('(min-width: 1200px)').matches ? 8 : 6)
const historyPanel = ref<HTMLElement>()
const tableWrap = ref<HTMLElement>()
let historyRequest = 0

const selectedSources = computed(() => lines.find(item => item.code === line.value)?.sourceLines || [line.value])
type DeviceRow = {
  code: string
  name: string
  model: boolean
  source: string | null
  live?: DeviceView
}
const devicesByCode = computed(() => new Map(store.devices.map(device => [device.deviceCode, device])))
const rows = computed<DeviceRow[]>(() => scope.value === 'model'
  ? FACTORY_MODEL_DEVICES.map(device => ({
    code: device.code, name: device.name, model: true, source: device.telemetry,
    live: device.telemetry ? devicesByCode.value.get(device.telemetry) : undefined,
  }))
  : store.devices.map(device => ({
    code: device.deviceCode, name: device.deviceName, model: false, source: device.deviceCode, live: device,
  })))
const filtered = computed(() => rows.value.filter(row =>
  (scope.value === 'model' || line.value === 'ALL' || (row.live && selectedSources.value.includes(row.live.lineCode))) &&
  (status.value === 'ALL' || (row.source && (row.live?.status || 'OFFLINE') === status.value)) &&
  `${row.name} ${row.code} ${row.source || ''} ${row.live?.deviceType || ''}`.toLowerCase().includes(keyword.value.trim().toLowerCase())
))
const selectedRow = computed(() => rows.value.find(row => row.code === selectedCode.value))
const selectedDevice = computed(() => selectedRow.value?.live)
const logistics = computed(() => logisticsReadings(store.connected
  ? logisticsRuntime(devicesByCode.value.get('CONVEYOR_001'), store.lineStatus(store.selectedLine)) : undefined))
const selectedLogistics = computed(() => logistics.value[selectedCode.value])
const selectedSource = computed(() => selectedRow.value?.source || '')
const pageCount = computed(() => Math.max(1, Math.ceil(filtered.value.length / pageSize.value)))
const pageDevices = computed(() => filtered.value.slice((page.value - 1) * pageSize.value, page.value * pageSize.value))
const pageStart = computed(() => filtered.value.length ? (page.value - 1) * pageSize.value + 1 : 0)
const pageEnd = computed(() => Math.min(page.value * pageSize.value, filtered.value.length))
function changePage(value: number) {
  page.value = Math.max(1, Math.min(value, pageCount.value))
  if (!pageDevices.value.some(row => row.code === selectedCode.value)) selectedCode.value = pageDevices.value[0]?.code || ''
}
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
const timeFormatter = new Intl.DateTimeFormat('zh-CN', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' })
const countFormatter = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 0 })
const largeNumberFormatter = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 1 })
const numberFormatter = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 3 })

function formatTime(value: string) {
  const ms = parseTime(value)
  return ms ? timeFormatter.format(ms) : value || '--'
}
function formatNumber(value: unknown, key = '') {
  if (value == null) return '--'
  const number = Number(value)
  if (!Number.isFinite(number)) return '--'
  const formatter = key === 'productCount' ? countFormatter : Math.abs(number) >= 100 ? largeNumberFormatter : numberFormatter
  return formatter.format(number)
}
function metricText(value: unknown, key: string, deviceType?: string) {
  const unit = metricUnit(key, deviceType)
  const formatted = formatNumber(value, key)
  return formatted === '--' ? formatted : `${formatted}${unit ? ` ${unit}` : ''}`
}
function dynamicEntries(device?: DeviceView): [string, number][] {
  return Object.entries(device?.metrics || {}).filter(([key, value]) => isDynamicMetric(key, value)) as [string, number][]
}

const filteredDynamicKeys = computed(() => {
  const keys = new Set<string>()
  for (const point of historyPoints.value) {
    for (const [key, value] of Object.entries(point.metrics || {})) {
      if (isDynamicMetric(key, value)) keys.add(key)
    }
  }
  // Stable measurements are still valid trends; a flat speed/temperature curve
  // must not disappear just because the machine is operating steadily.
  return [...keys]
})
const liveHistory = computed(() => store.telemetryHistory[selectedSource.value] || [])
const historyPoints = computed<HistoryPoint[]>(() => {
  const merged = new Map<number, HistoryPoint>()
  const add = (point: HistoryPoint) => {
    const time = parseTime(point.timestamp)
    if (time) merged.set(Math.round(time / 1000), { ...point, timestamp: String(point.timestamp) })
  }
  historical.value.forEach(add)
  liveHistory.value.forEach(add)
  return [...merged.entries()].sort((left, right) => left[0] - right[0]).map(([, point]) => point).slice(-500)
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
  return `${delta > 0 ? '+' : ''}${formatNumber(delta, selectedMetric.value)}${unit ? ` ${unit}` : ''}`
})
const percentText = computed(() => comparison.value.percent == null ? '暂无可比数据' : `${comparison.value.percent > 0 ? '+' : ''}${comparison.value.percent.toFixed(2)}%`)
const historySource = computed(() => historical.value.length
  ? (liveHistory.value.length ? '历史库 + 实时采样' : '历史数据库')
  : '本次会话实时采样')
const chartableKeys = filteredDynamicKeys
const metricType = computed(() => selectedDevice.value?.deviceType)
const chartOption = computed(() => {
  const key = selectedMetric.value
  const points = seriesPoints.value
  const type = metricType.value
  const color = '#27d7c7'
  return {
    __height: 235,
    animation: false,
    grid: { left: 52, right: 22, top: 24, bottom: 36 },
    tooltip: { trigger: 'axis', backgroundColor: '#0c1a28', borderColor: '#2a526a', textStyle: { color: '#dcebf3' }, valueFormatter: (value: unknown) => metricText(value, key, type) },
    xAxis: { type: 'category', boundaryGap: false, data: points.map(point => formatTime(point.timestamp)), axisTick: { show: false }, axisLine: { lineStyle: { color: '#29445a' } }, axisLabel: { color: '#7694a9', fontSize: 9, hideOverlap: true } },
    yAxis: { type: 'value', scale: true, splitLine: { lineStyle: { color: '#182d40' } }, axisLabel: { color: '#7694a9', fontSize: 9 } },
    series: [{
      id: key, name: metricName(key, type), type: 'line', smooth: false, symbol: 'circle', symbolSize: 5, showSymbol: false,
      data: points.map(point => Number(point.metrics[key])),
      lineStyle: { width: 2, color }, itemStyle: { color },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: '#27d7c745' }, { offset: 1, color: '#27d7c700' }] } }
    }]
  }
})

async function loadHistory(deviceCode: string, manual = false) {
  const request = ++historyRequest
  historyLoading.value = true
  historyError.value = ''
  try {
    const response = await api.get(`/api/telemetry/${encodeURIComponent(deviceCode)}`, { params: { limit: 500 } })
    if (selectedSource.value !== deviceCode || request !== historyRequest) return
    historical.value = (response.data as HistoryRow[]).map(row => ({ timestamp: row.collectedAt, status: row.status, metrics: parsePayload(row.payload) }))
    if (manual) lastHistoryRefresh.value = Date.now()
  } catch {
    if (selectedSource.value === deviceCode && request === historyRequest) {
      historyError.value = historical.value.length
        ? '刷新失败，继续显示已加载的记录。'
        : '历史数据库暂不可用，当前使用本次会话收到的实时采样'
    }
  } finally {
    if (selectedSource.value === deviceCode && request === historyRequest) historyLoading.value = false
  }
}
function refreshHistory() {
  if (selectedSource.value && !historyLoading.value) void loadHistory(selectedSource.value, true)
}
async function selectDevice(deviceCode: string) {
  if (selectedCode.value === deviceCode) return
  selectedCode.value = deviceCode
  if (matchMedia('(min-width: 1200px)').matches) return
  await nextTick()
  historyPanel.value?.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}
function mainMetric(device?: DeviceView) {
  const entries = dynamicEntries(device)
  if (!entries.length) return '等待动态遥测'
  return entries.slice(0, 2).map(([key, value]) => `${metricName(key, device?.deviceType)} ${metricText(value, key, device?.deviceType)}`).join(' · ')
}

watch([keyword, line, status, pageSize, scope], () => {
  page.value = 1
  if (tableWrap.value) tableWrap.value.scrollTop = 0
  selectedCode.value = pageDevices.value[0]?.code || ''
}, { flush: 'sync' })
watch(page, () => { if (tableWrap.value) tableWrap.value.scrollTop = 0 })
watch([selectedCode, page], () => {
  const table = tableWrap.value
  const row = table?.querySelector('tbody tr[aria-selected="true"]')
  const header = table?.querySelector('thead')
  if (!table || !row || !header) return

  const viewport = table.getBoundingClientRect()
  const visibleTop = viewport.top + header.getBoundingClientRect().height
  const rowBounds = row.getBoundingClientRect()
  const visibleBottom = viewport.top + table.clientHeight
  if (rowBounds.top < visibleTop) table.scrollTop += rowBounds.top - visibleTop
  else if (rowBounds.bottom > visibleBottom) table.scrollTop += rowBounds.bottom - visibleBottom
}, { flush: 'post' })
watch(() => filtered.value.map(row => row.code), codes => {
  if (!codes.length) { selectedCode.value = ''; return }
  page.value = Math.min(page.value, pageCount.value)
  if (!selectedCode.value || !codes.includes(selectedCode.value)) {
    const target = filtered.value.find(row => row.code === route.query.device || row.source === route.query.device) || pageDevices.value[0]
    selectedCode.value = target?.code || ''
    if (target) page.value = Math.floor(codes.indexOf(target.code) / pageSize.value) + 1
  }
}, { immediate: true })
watch(() => route.query.device, code => {
  if (typeof code !== 'string' || !code) return
  scope.value = FACTORY_MODEL_DEVICES.some(device => device.code === code || device.telemetry === code) ? 'model' : 'telemetry'
  keyword.value = ''
  line.value = 'ALL'
  status.value = 'ALL'
  let index = filtered.value.findIndex(row => row.code === code)
  if (index < 0) index = filtered.value.findIndex(row => row.source === code)
  if (index < 0) { selectedCode.value = ''; return }
  page.value = Math.floor(index / pageSize.value) + 1
  selectedCode.value = filtered.value[index].code
}, { immediate: true })
watch(selectedSource, code => {
  selectedMetric.value = ''
  historical.value = []
  historyError.value = ''
  lastHistoryRefresh.value = undefined
  if (code) loadHistory(code)
  else { historyRequest++; historyLoading.value = false }
}, { immediate: true })
watch(chartableKeys, keys => {
  if (!keys.includes(selectedMetric.value)) selectedMetric.value = keys[0] || ''
}, { immediate: true })
</script>
<template>
  <div class="page devices-page">
    <div class="page-head"><div><h1>设备实时数据</h1><p>选择设备查看实时值、上一时刻对比和历史趋势</p></div><span class="tag">{{ scope === 'model' ? FACTORY_MODEL_VERSION + ' 三维设备' : '遥测点位' }} {{ rows.length }}</span></div>

    <section class="panel data-panel">
      <div class="filters">
        <div class="search"><Search/><input v-model="keyword" aria-label="搜索设备" placeholder="搜索设备名称、编号或类型"></div>
        <select v-model="scope" class="select" aria-label="设备范围">
          <option value="model">三维设备</option>
          <option value="telemetry">全部遥测</option>
        </select>
        <select v-if="scope === 'telemetry'" v-model="line" class="select" aria-label="筛选生产线"><option value="ALL">全部生产线</option><option v-for="item in lines" :key="item.code" :value="item.code">{{ item.name }}</option></select>
        <select v-model="status" class="select" aria-label="筛选设备状态"><option value="ALL">全部状态</option><option value="RUNNING">运行中</option><option value="STOPPED">已停止</option><option value="FAULT">故障</option><option value="OFFLINE">离线</option></select>
        <span class="filter-count"><SlidersHorizontal/>共 {{ filtered.length }} 条结果</span>
      </div>
      <div class="table-hint"><Activity/>{{ scope === 'model' ? '选择设备查看遥测趋势或物流仿真数据，点「三维定位」查看模型' : '选择遥测点位查看实时数据和历史趋势' }}</div>
      <div ref="tableWrap" class="table-wrap">
        <table class="data-table">
          <thead><tr><th>设备</th><th>设备类型</th><th>所属生产线</th><th>实时状态</th><th>动态指标</th><th>最后更新</th></tr></thead>
          <tbody>
            <tr v-for="row in pageDevices" :key="row.code" :class="{selected:selectedCode===row.code}" :aria-selected="selectedCode===row.code" tabindex="0" @click="selectDevice(row.code)" @keydown.enter.self="selectDevice(row.code)" @keydown.space.self.prevent="selectDevice(row.code)">
              <td>
                <b>{{ row.name }}</b><small class="mono">{{ row.code }}</small>
                <span v-if="!row.model && !hasModelTelemetry(row.code)" class="model-flag">仅遥测</span>
              </td>
              <td>{{ row.model ? '三维设备' : row.live?.deviceType }}</td>
              <td>{{ lines.find(item => item.sourceLines.includes(row.live?.lineCode || ''))?.name || row.live?.lineCode || '—' }}</td>
              <td><span v-if="row.source" :class="['status', row.live?.status || 'OFFLINE']">{{ row.live ? statusLabel(row.live.status) : '等待遥测' }}</span><span v-else-if="LOGISTICS_MODEL_CODES.has(row.code)">{{ logistics[row.code]?.phase || '等待仿真数据' }}</span><span v-else>暂无独立遥测</span></td>
              <td>{{ row.source ? mainMetric(row.live) : logistics[row.code]?.metrics.map(metric => metric.label + ' ' + metric.value).join(' · ') || '—' }}</td>
              <td>{{ row.live?.timestamp ? formatTime(row.live.timestamp) : '—' }}</td>
            </tr>
          </tbody>
        </table>
        <div v-if="!filtered.length" class="empty"><span><b>没有符合条件的设备</b>请调整筛选条件</span></div>
      </div>
      <nav class="device-pagination" aria-label="设备列表分页">
        <span class="page-summary" aria-live="polite">第 {{ pageStart }}–{{ pageEnd }} 条 / 共 {{ filtered.length }} 台</span>
        <label>每页 <select v-model.number="pageSize" class="select" aria-label="每页设备数量"><option :value="4">4 条</option><option :value="6">6 条</option><option :value="8">8 条</option><option :value="12">12 条</option></select></label>
        <div class="page-buttons"><button type="button" class="btn" :disabled="page===1" :title="page===1 ? '已是第一页' : undefined" @click="changePage(page-1)">上一页</button><span>{{ page }} / {{ pageCount }}</span><button type="button" class="btn" :disabled="page>=pageCount" :title="page>=pageCount ? '已是最后一页' : undefined" @click="changePage(page+1)">下一页</button></div>
      </nav>
    </section>

    <section v-if="selectedRow" ref="historyPanel" class="panel history-panel" aria-label="选中设备历史趋势">
      <header class="history-head">
        <div>
          <h2>{{ selectedRow.name }} · {{ selectedSource ? '趋势对比' : '设备详情' }}</h2>
          <p><span class="mono">{{ selectedRow.code }}</span><template v-if="selectedLineName"> · {{ selectedLineName }}</template><template v-if="selectedSource"> · {{ selectedDevice ? statusLabel(selectedDevice.status) : '等待遥测' }}</template></p>
          <p v-if="selectedRow.model && selectedSource === 'ROBOT_001'">三台机械臂共用模拟遥测 ROBOT_001</p>
          <p v-else-if="selectedRow.model && selectedSource && selectedSource !== selectedRow.code">遥测来源 {{ selectedSource }}</p>
        </div>
        <div class="history-tools">
          <RouterLink v-if="selectedRow.model" class="btn" :to="{ path: '/twin', query: { device: selectedRow.code } }">三维定位</RouterLink>
          <template v-if="selectedSource">
            <span class="source-tag" role="status"><Activity/>{{ historyLoading ? '正在读取历史记录' : lastHistoryRefresh && !historyError ? '历史已刷新 · ' + timeFormatter.format(lastHistoryRefresh) : historySource }}</span>
            <button type="button" class="btn" :disabled="historyLoading" @click="refreshHistory"><RefreshCw :class="{spinning:historyLoading}"/>{{ historyLoading ? '读取中…' : '刷新历史' }}</button>
          </template>
        </div>
      </header>
      <div v-if="LOGISTICS_MODEL_CODES.has(selectedCode)" class="logistics-readings">
        <p>产线仿真 · {{ selectedLogistics?.phase || '等待产线数据' }}</p>
        <dl v-if="selectedLogistics">
          <div v-for="metric in selectedLogistics.metrics" :key="metric.label"><dt>{{ metric.label }}</dt><dd>{{ metric.value }}</dd></div>
        </dl>
      </div>
      <div v-else-if="!selectedSource" class="empty chart-empty">该设备有三维模型，暂无独立遥测数据。</div>
      <template v-else>
        <div class="metric-tabs">
          <button v-for="key in chartableKeys" :key="key" type="button" :class="{active:selectedMetric===key}" :aria-pressed="selectedMetric===key" @click="selectedMetric=key"><span>{{ metricName(key, metricType) }}</span><small>{{ metricUnit(key,metricType) || '数值' }}</small></button>
          <span v-if="!chartableKeys.length" class="no-metrics">暂无可绘制的动态数值指标</span>
        </div>
        <div class="history-body">
          <div class="trend-chart"><EChart v-if="seriesPoints.length" :key="`${selectedCode}:${selectedMetric}`" :option="chartOption" history/>
          <div v-else class="empty chart-empty" role="status"><span><b>{{ historyLoading ? '正在加载历史趋势' : '等待动态指标数据' }}</b>{{ historyLoading ? '读取所选设备最近采样' : '有动态数值采样后显示曲线，可尝试选择其他设备' }}</span></div></div>
          <div class="compare-grid">
            <div><span>当前时刻</span><b>{{ metricText(comparison.value,selectedMetric,selectedDevice?.deviceType) }}</b><small>{{ formatTime(comparison.latestTime) }}</small></div>
            <div><span>上一时刻</span><b>{{ metricText(comparison.previousValue,selectedMetric,selectedDevice?.deviceType) }}</b><small>{{ formatTime(comparison.previousTime) }}</small></div>
            <div :class="['change-card',changeDirection]"><span>时段变化</span><b><TrendingUp v-if="changeDirection==='up'"/><TrendingDown v-else-if="changeDirection==='down'"/>{{ changeText }}</b><small>{{ percentText }}</small></div>
            <div><span>历史范围</span><b>{{ seriesPoints.length ? `${formatNumber(Math.min(...seriesPoints.map(point=>Number(point.metrics[selectedMetric]))),selectedMetric)} - ${formatNumber(Math.max(...seriesPoints.map(point=>Number(point.metrics[selectedMetric]))),selectedMetric)}` : '--' }}</b><small>最近 {{ historyPoints.length }} 个采样点</small></div>
          </div>
          <p v-if="historyError" class="history-warning">{{ historyError }}</p>
        </div>
        <footer class="history-note">最多展示最近 500 个采样点。拖动时间轴浏览历史，拖动两端手柄调整范围；点击「返回实时」继续跟随。下方数值卡片保持实时更新。</footer>
      </template>
    </section>
  </div>
</template>
<style scoped>
.devices-page .btn:hover,.devices-page .btn:active{transform:none}
.data-panel{overflow:hidden}.filters{min-height:68px;padding:14px 17px;display:flex;align-items:center;gap:11px;border-bottom:1px solid var(--line);background:rgba(7,17,28,.28)}.search{height:38px;min-width:280px;display:flex;align-items:center;border:1px solid #2a455b;border-radius:2px;background:#0a1623;padding:0 11px}.search:focus-within{border-color:var(--teal);box-shadow:0 0 0 3px rgba(39,215,199,.05)}.search svg{width:16px;color:#5f839a}.search input{border:0;outline:0;padding-left:9px;width:100%;font-size:11px;background:transparent;color:var(--ink)}.filter-count{margin-left:auto;display:flex;gap:6px;align-items:center;font-size:10px;color:var(--muted)}.filter-count svg{width:14px;color:var(--teal)}.table-hint{height:38px;padding:0 17px;display:flex;align-items:center;gap:7px;border-bottom:1px solid #1a2e40;background:#0a1623;color:#68899f;font-size:10px}.table-hint svg{width:14px;color:var(--teal)}.data-table tbody tr{cursor:pointer}.data-table tbody tr.selected td{background:rgba(39,215,199,.075);color:#d7e9f2}.data-table tbody tr.selected td:first-child{box-shadow:inset 3px 0 var(--teal)}.data-table td:first-child b,.data-table td:first-child small{display:block}.data-table td:first-child b{font-size:12px;margin-bottom:5px;color:#d5e5ee}.history-panel{margin-top:16px;overflow:hidden}.history-head{padding:20px 22px;display:flex;align-items:center;justify-content:space-between;gap:16px;border-bottom:1px solid var(--line);background:linear-gradient(90deg,rgba(39,215,199,.04),transparent)}.history-head h2{font-size:17px;margin:5px 0;color:#e1edf4}.history-head p{font-size:10px;color:var(--muted);margin:0}.history-tools{display:flex;align-items:center;gap:10px}.history-tools .btn svg{width:15px}.source-tag{display:flex;align-items:center;gap:6px;color:var(--teal);font-size:10px}.source-tag svg{width:13px}.spinning{animation:spin .8s linear infinite}.metric-tabs{display:flex;align-items:stretch;gap:9px;flex-wrap:wrap;padding:15px 21px;background:#0a1623;border-bottom:1px solid var(--line)}.metric-tabs button{min-width:90px;padding:9px 11px;border:1px solid #29445a;border-radius:2px;background:#101f30;text-align:left;cursor:pointer;color:#b8cedb}.metric-tabs button.active{border-color:var(--teal);background:rgba(39,215,199,.09);box-shadow:inset 0 -2px var(--teal)}.metric-tabs span,.metric-tabs small{display:block}.metric-tabs span{font-size:10px;color:inherit}.metric-tabs small{font-size:8px;color:var(--muted);margin-top:5px}.no-metrics{align-self:center;font-size:10px;color:var(--muted)}.history-body{padding:20px 22px 8px}.compare-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:11px;margin-bottom:14px}.compare-grid>div{padding:14px;border:1px solid #213a4f;background:linear-gradient(135deg,#102033,#0b1724)}.compare-grid span,.compare-grid b,.compare-grid small{display:block}.compare-grid span{font-size:9px;color:var(--muted);letter-spacing:.4px}.compare-grid b{font:600 17px Consolas;margin-top:7px;display:flex;align-items:center;gap:5px;color:#dcebf3}.compare-grid b svg{width:15px}.compare-grid small{font-size:9px;color:#5f8197;margin-top:6px}.change-card.up b{color:var(--amber)}.change-card.down b{color:var(--blue)}.chart-empty{min-height:240px}.history-warning{margin:9px 0 0;padding:10px 12px;background:rgba(240,185,87,.08);border:1px solid rgba(240,185,87,.2);color:var(--amber);font-size:10px}.history-note{margin:0;padding:12px 21px;border-top:1px solid #1a2e40;background:#091522;color:#5e7e94;font-size:9px}@keyframes spin{to{transform:rotate(360deg)}}@media(max-width:900px){.compare-grid{grid-template-columns:1fr 1fr}}@media(max-width:750px){.filters{align-items:stretch;flex-direction:column}.search{min-width:0}.filter-count{margin-left:0}.history-head{align-items:flex-start;flex-direction:column}.history-tools{width:100%;justify-content:space-between}.data-table{min-width:850px}}@media(max-width:480px){.compare-grid{grid-template-columns:1fr}.history-body{padding-inline:13px}.metric-tabs{padding-inline:13px}}
.devices-page .page-head{margin-bottom:18px}.devices-page .filters{min-height:54px;padding:10px 14px;flex-wrap:wrap;gap:8px}.devices-page .search{min-width:180px;flex:1}.devices-page .filter-count{white-space:nowrap}.devices-page .table-hint{height:auto;min-height:32px;padding:7px 14px;line-height:1.5}.devices-page .data-table th{height:36px;padding:0 13px}.devices-page .data-table td{height:48px;padding:7px 13px}.devices-page .data-table td:first-child b{margin-bottom:3px}.devices-page .table-wrap{max-height:250px;overflow:auto}.devices-page .data-table thead th{position:sticky;top:0;z-index:1}.device-pagination{display:flex;align-items:center;gap:12px;justify-content:space-between;padding:10px 14px;border-top:1px solid var(--line);flex-wrap:wrap;font-size:11px;color:var(--muted)}.device-pagination label{display:flex;align-items:center;gap:6px}.device-pagination .select{height:30px;font-size:11px;padding:0 7px}.page-buttons{display:flex;align-items:center;gap:10px}.page-buttons .btn{height:30px;font-size:11px;padding:0 10px}.page-buttons>span{min-width:38px;text-align:center;font-variant-numeric:tabular-nums}.devices-page .history-panel{scroll-margin:18px}.devices-page .history-head{padding:15px 18px;flex-wrap:wrap;gap:10px}.devices-page .history-head h2{font-size:15px}.devices-page .history-head p{line-height:1.6}.devices-page .history-tools{gap:8px}.devices-page .history-tools .btn{height:30px;font-size:11px}.devices-page .metric-tabs{padding:9px 16px;gap:6px}.devices-page .metric-tabs button{min-width:0;display:flex;align-items:center;gap:7px;padding:6px 10px;border-radius:5px}.devices-page .metric-tabs small{margin:0}.devices-page .history-body{padding:10px 16px 12px}.devices-page .compare-grid{margin:5px 0 0;gap:8px}.devices-page .compare-grid>div{padding:10px;border-radius:6px;min-width:0}.devices-page .compare-grid b{font-size:14px;overflow-wrap:anywhere;flex-wrap:wrap}.devices-page .compare-grid small{line-height:1.5}.devices-page .chart-empty{min-height:235px}.devices-page .history-note{padding:10px 16px;line-height:1.6}.devices-page .trend-chart{min-width:0}
.model-flag{display:inline-block;margin-left:7px;padding:1px 6px;border:1px solid #e7af4d55;border-radius:3px;background:#e7af4d14;color:#e7af4d;font-size:9px;letter-spacing:.3px;vertical-align:2px}
@media(min-width:1200px){.devices-page{display:grid;grid-template-columns:minmax(390px,1fr) minmax(0,1.2fr);gap:18px;align-items:start}.devices-page .page-head{grid-column:1/-1;margin-bottom:0}.devices-page .history-panel{margin-top:0}.devices-page .filters .search{flex-basis:100%}.devices-page .filters .select{flex:1;min-width:0;max-width:230px;font-size:11px}.devices-page .table-wrap{max-height:300px}.devices-page .data-table{table-layout:fixed}.devices-page .data-table th:nth-child(2),.devices-page .data-table td:nth-child(2),.devices-page .data-table th:nth-child(3),.devices-page .data-table td:nth-child(3){display:none}.devices-page .data-table th:first-child{width:28%}.devices-page .data-table th:nth-child(4){width:20%}.devices-page .data-table th:nth-child(5){width:34%}.devices-page .data-table th:last-child{width:18%}.devices-page .data-table td{white-space:normal;overflow-wrap:anywhere;font-size:11px;height:64px}.devices-page .data-table td:first-child b{font-size:11px}.devices-page .data-table td .mono{font-size:9px}.devices-page .data-table .status{font-size:10px;padding:4px 5px;gap:4px}.devices-page .data-table th{padding:0 10px}.devices-page .data-table td{padding:8px 10px}.devices-page .history-tools{width:100%;justify-content:space-between}.devices-page .compare-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.devices-page .history-head{min-height:115px}.devices-page .metric-tabs{min-height:49px}}
@media(max-width:750px){.devices-page .filters{display:grid;grid-template-columns:1fr 1fr}.devices-page .search{grid-column:1/-1}.devices-page .filters .select{width:100%;min-width:0;font-size:11px}.devices-page .filter-count{grid-column:1/-1}.devices-page .table-wrap{max-height:240px}.devices-page .data-table{min-width:720px}.devices-page .compare-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.devices-page .history-body{padding-inline:10px}.devices-page .history-head{padding:14px}.devices-page .history-panel{scroll-margin:10px}.devices-page .page-summary{width:100%}.device-pagination{gap:9px}.device-pagination .page-buttons{margin-left:auto}}
@media(min-width:1200px){
  .devices-page{align-items:stretch}
  .devices-page .data-panel{align-self:start;display:flex;flex-direction:column;min-width:0}
  .devices-page .filters,.devices-page .table-hint,.devices-page .device-pagination{flex-shrink:0}
  .devices-page .table-wrap{flex:1 1 auto;min-height:140px;max-height:clamp(300px,calc(100dvh - 400px),540px)}
  .devices-page .data-table thead tr{height:36px}
  .devices-page .data-table td{height:60px}
  .devices-page .history-panel{display:flex;flex-direction:column;min-width:0}
  .devices-page .history-body{flex:1}
  /* Override EChart's default inline height only for this desktop trend panel. */
  .devices-page .trend-chart :deep(.chart){height:clamp(260px,30vh,320px)!important}
  .devices-page .chart-empty{min-height:clamp(260px,30vh,320px)}
}
.logistics-readings{padding:12px 16px 16px;color:var(--muted)}
.logistics-readings dl{display:flex;flex-wrap:wrap;gap:16px;margin:12px 0 0}
.logistics-readings dt{font-size:11px}
.logistics-readings dd{margin:4px 0 0;color:var(--text,#e3ecff);font-weight:600}
</style>
