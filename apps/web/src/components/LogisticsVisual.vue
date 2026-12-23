<script setup lang="ts">
import { computed } from 'vue'
import { Archive, Layers, Package, Truck } from '@lucide/vue'
import {
  BATCH_SIZE, OUTFEED_CELL_ORDER, RESERVE_CAPACITY, TRANSFER_DURATION,
  WAREHOUSE_BAYS_PER_ROW, WAREHOUSE_CAPACITY, WAREHOUSE_LEVEL_COUNT,
} from '../../../../models/continuous-factory-web/warehouse-motion.js'
import type { LogisticsReading, LogisticsState } from '../data/continuousFactory'

const props = defineProps<{
  code: string
  reading?: LogisticsReading
  state?: LogisticsState
}>()

const transferSteps = ['满盘接驳', '运往仓门', '通过仓门', '整盘上架', '空载返回']
const transferIndex = computed(() => transferSteps.indexOf(props.reading?.phase ?? ''))
const fill = computed(() => {
  const state = props.state
  if (!state) return undefined
  switch (props.code) {
    case 'TRAY_OUT_001': return { value: state.filling, max: BATCH_SIZE, unit: '件', label: '当前装载', free: '剩余空位', freeUnit: '个' }
    case 'TRAY_LIFT_001': return { value: state.reserves, max: RESERVE_CAPACITY, unit: '盘', label: '可用备盘', free: '待补托盘', freeUnit: '盘' }
    case 'WAREHOUSE_001': return { value: state.stored, max: WAREHOUSE_CAPACITY, unit: '盘', label: '模拟在库', free: '空闲库位', freeUnit: '个' }
    case 'AMR_001': return { value: Math.floor(state.transfer), max: TRANSFER_DURATION, unit: '秒', label: '本趟用时', free: '剩余时间', freeUnit: '秒' }
  }
})
const diagram = computed(() => ({
  TRAY_OUT_001: { title: '托盘装载', icon: Package, filled: '已放置', empty: '空槽' },
  TRAY_LIFT_001: { title: '备盘堆叠', icon: Layers, filled: '有托盘', empty: '空位' },
  AMR_001: { title: '搬运进度', icon: Truck, filled: '', empty: '' },
  WAREHOUSE_001: { title: '仓库库位', icon: Archive, filled: '已占用', empty: '空库位' },
}[props.code]))
const percentage = computed(() => fill.value ? Math.round(fill.value.value / fill.value.max * 100) : 0)
const rackRows = Array.from({ length: WAREHOUSE_CAPACITY / (WAREHOUSE_BAYS_PER_ROW * WAREHOUSE_LEVEL_COUNT) },
  (_, row) => Array.from({ length: WAREHOUSE_LEVEL_COUNT }, (_, index) => {
    const level = WAREHOUSE_LEVEL_COUNT - index
    return {
      level,
      slots: Array.from({ length: WAREHOUSE_BAYS_PER_ROW }, (_, bay) => ({
        label: String.fromCharCode(65 + row) + String(bay + 1).padStart(2, '0'),
        index: (level - 1) * (WAREHOUSE_CAPACITY / WAREHOUSE_LEVEL_COUNT) + row * WAREHOUSE_BAYS_PER_ROW + bay,
      })),
    }
  }))
</script>

<template>
  <section v-if="diagram" class="logistics-visual" :aria-label="diagram.title">
    <div class="logistics-head">
      <div class="logistics-title">
        <component :is="diagram.icon" class="heading-icon" aria-hidden="true" />
        <div><h3>{{ diagram.title }}</h3><p>产线仿真</p></div>
      </div>
      <span class="phase-label">{{ reading?.phase || '等待产线数据' }}</span>
    </div>

    <template v-if="state && fill">
      <div v-if="code === 'TRAY_OUT_001'" class="diagram tray-diagram" role="img" :aria-label="'托盘已装 ' + fill.value + ' 件，共 ' + fill.max + ' 个槽位'">
        <div class="tray-board" aria-hidden="true">
          <div
            v-for="([x, y], index) in OUTFEED_CELL_ORDER" :key="index"
            class="tray-cell" :class="{ filled: index < fill.value }"
            :style="{ gridColumn: x + 2, gridRow: y + 2 }"
          >
            <span class="cell-index">{{ index + 1 }}</span><Package v-if="index < fill.value" />
          </div>
        </div>
      </div>

      <div v-else-if="code === 'TRAY_LIFT_001'" class="diagram lift-diagram" role="img" :aria-label="'空盘升降架有 ' + fill.value + ' 盘，共 ' + fill.max + ' 层备盘位'">
        <div class="lift-board" aria-hidden="true">
          <div v-for="level in RESERVE_CAPACITY" :key="level" class="lift-level" :class="{ filled: level > RESERVE_CAPACITY - fill.value }">
            <span>第 {{ RESERVE_CAPACITY - level + 1 }} 层</span>
            <span class="lift-tray"><Layers v-if="level > RESERVE_CAPACITY - fill.value" /></span>
          </div>
        </div>
      </div>

      <div v-else-if="code === 'WAREHOUSE_001'" class="diagram rack-diagram" role="img" :aria-label="'仓库已占用 ' + fill.value + ' 个库位，共 ' + fill.max + ' 个'">
        <div v-for="(levels, row) in rackRows" :key="row" class="rack-bank" aria-hidden="true">
          <div v-for="{ level, slots } in levels" :key="level" class="rack-level" :style="{ gridTemplateColumns: '17px repeat(' + slots.length + ', minmax(0, 1fr))' }">
            <span>{{ level }}F</span>
            <span
              v-for="slot in slots" :key="slot.index" class="rack-slot" :class="{ filled: slot.index < fill.value }"
              :title="slot.label + ' 第 ' + level + ' 层 · ' + (slot.index < fill.value ? '已占用' : '空库位')"
            >{{ slot.label }}</span>
          </div>
        </div>
      </div>

      <div v-else class="diagram transfer-diagram">
        <ol aria-label="搬运阶段">
          <li v-for="(step, index) in transferSteps" :key="step" :class="{ current: index === transferIndex, done: index < transferIndex }" :aria-current="index === transferIndex ? 'step' : undefined">
            <span>{{ index + 1 }}</span><b>{{ step }}</b>
          </li>
        </ol>
      </div>

      <div v-if="diagram.filled" class="diagram-legend" aria-hidden="true">
        <span class="occupied">{{ diagram.filled }}</span><span>{{ diagram.empty }}</span>
      </div>
      <div class="logistics-summary">
        <div class="load-reading">
          <span>{{ fill.label }}</span><strong>{{ fill.value }} <small>/ {{ fill.max }} {{ fill.unit }}</small></strong>
        </div>
        <div class="load-track">
          <progress :aria-label="fill.label" :value="fill.value" :max="fill.max" />
          <span>{{ percentage }}%</span>
        </div>
      </div>
      <dl class="logistics-secondary">
        <div><dt>{{ fill.free }}</dt><dd>{{ fill.max - fill.value }} {{ fill.freeUnit }}</dd></div>
        <div v-if="code === 'AMR_001'"><dt>当前批次</dt><dd>{{ state.batch + 1 }}</dd></div>
        <div v-if="code === 'WAREHOUSE_001'"><dt>累计入库</dt><dd>{{ state.received }} 盘</dd></div>
      </dl>
    </template>
    <div v-else class="empty logistics-empty">
      <span><b>暂无物流仿真数据</b>收到输送线的运行时钟后显示图表。</span>
    </div>
  </section>
</template>

<style scoped>
.logistics-visual {
  --filled-bg: color-mix(in srgb, var(--teal) 19%, var(--panel));
  --filled-border: color-mix(in srgb, var(--teal) 57%, var(--line));
  padding: 17px 18px 20px; display: flex; flex-direction: column; gap: 14px;
}
.logistics-head, .logistics-title, .logistics-summary, .load-track { display: flex; align-items: center; gap: 10px; }
.logistics-head { justify-content: space-between; flex-wrap: wrap; }
.logistics-title h3 { margin: 0; font-size: 15px; color: var(--ink); }
.logistics-title p { margin: 2px 0 0; color: var(--muted); font-size: 11px; }
.heading-icon { width: 20px; height: 20px; flex-shrink: 0; color: var(--teal); }
.phase-label { padding: 4px 8px; border: 1px solid var(--line); border-radius: 4px; color: var(--teal); font-size: 11px; }
.diagram {
  display: grid; place-items: center; min-height: 170px; padding: 16px; border: 1px solid var(--line); border-radius: 8px;
  background: repeating-linear-gradient(90deg, var(--grid-line) 0 1px, transparent 1px 24px), var(--panel);
}
.tray-board {
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 7px; width: min(100%, 230px);
  padding: 9px; border: 1px solid var(--line); border-radius: 7px; background: var(--panel-raised);
}
.tray-cell {
  position: relative; display: grid; place-items: center; min-height: 38px; aspect-ratio: 1.45;
  border: 1px dashed var(--line); border-radius: 4px; background: var(--panel); color: var(--muted);
}
.tray-cell.filled, .rack-slot.filled { border: 1px solid var(--filled-border); background: var(--filled-bg); color: var(--teal); }
.cell-index { position: absolute; top: 3px; left: 5px; font: 10px Consolas, monospace; }
.tray-cell svg { width: 19px; height: 19px; }
.lift-board {
  width: min(100%, 245px); padding: 7px 12px; border-inline: 3px solid var(--line);
  border-bottom: 3px solid var(--line); background: var(--panel-raised);
}
.lift-level { display: grid; grid-template-columns: 44px minmax(0, 1fr); align-items: center; gap: 9px; min-height: 26px; color: var(--muted); font-size: 10px; }
.lift-tray { display: grid; place-items: center; height: 18px; border: 1px dashed var(--line); border-radius: 3px; }
.lift-level.filled .lift-tray { color: var(--teal); border: 1px solid var(--filled-border); border-bottom-width: 3px; background: var(--filled-bg); }
.lift-tray svg { width: 13px; height: 13px; }
.rack-diagram { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.rack-bank { display: grid; gap: 4px; width: 100%; }
.rack-level { display: grid; gap: 3px; align-items: center; color: var(--muted); font: 9px Consolas, monospace; }
.rack-slot { display: grid; place-items: center; min-height: 24px; border-radius: 3px; border: 1px dashed var(--line); background: var(--panel); }
.transfer-diagram ol { width: 100%; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 5px; padding: 0; margin: 0; list-style: none; }
.transfer-diagram li { display: grid; justify-items: center; gap: 8px; color: var(--muted); text-align: center; font-size: 11px; }
.transfer-diagram li span { display: grid; place-items: center; width: 24px; height: 24px; border: 1px solid var(--line); border-radius: 50%; background: var(--panel-raised); font: 12px Consolas, monospace; }
.transfer-diagram li.current, .transfer-diagram li.done { color: var(--teal); }
.transfer-diagram li.current span, .transfer-diagram li.done span { border-color: var(--filled-border); background: var(--filled-bg); }
.diagram-legend { display: flex; justify-content: center; flex-wrap: wrap; gap: 12px; margin-top: -6px; color: var(--muted); font-size: 11px; }
.diagram-legend span { display: flex; align-items: center; gap: 5px; }
.diagram-legend span::before { content: ''; width: 10px; height: 10px; border: 1px dashed var(--line); border-radius: 2px; }
.diagram-legend .occupied::before { border: 1px solid var(--filled-border); background: var(--filled-bg); }
.logistics-summary { flex-wrap: wrap; justify-content: space-between; }
.load-reading { display: grid; gap: 3px; color: var(--muted); font-size: 11px; }
.load-reading strong { color: var(--ink); font: 650 23px 'Bahnschrift', Consolas, sans-serif; }
.load-reading small { font: 12px 'Segoe UI', 'Microsoft YaHei', sans-serif; color: var(--muted); }
.load-track { flex: 1; min-width: 145px; max-width: 64%; color: var(--teal); font: 12px Consolas, monospace; }
.load-track progress { appearance: none; width: 100%; height: 7px; border: 0; border-radius: 8px; overflow: hidden; background: var(--line); }
.load-track progress::-webkit-progress-bar { background: var(--line); }
.load-track progress::-webkit-progress-value { background: var(--teal); }
.load-track progress::-moz-progress-bar { background: var(--teal); }
.logistics-secondary { display: flex; flex-wrap: wrap; gap: 8px 24px; margin: 0; padding-top: 9px; border-top: 1px solid var(--line); font-size: 11px; }
.logistics-secondary div { display: flex; gap: 8px; align-items: baseline; color: var(--muted); }
.logistics-secondary dd { margin: 0; color: var(--ink); font-weight: 600; }
.logistics-empty { min-height: 150px; }
@media (max-width: 500px) {
  .logistics-visual { padding-inline: 12px; }
  .diagram { padding: 10px; }
  .rack-diagram { grid-template-columns: minmax(0, 1fr); }
  .transfer-diagram li { font-size: 10px; }
  .load-track { max-width: none; }
}
</style>
