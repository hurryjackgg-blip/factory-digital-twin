import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { computed, effectScope, nextTick, reactive, ref, watch } from 'vue'
import { parse } from '@vue/compiler-sfc'
import ts from 'typescript'
import * as echarts from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { DataZoomComponent, GridComponent, TooltipComponent } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'

const { descriptor } = parse(readFileSync(new URL('../src/components/EChart.vue', import.meta.url), 'utf8'))
const script = descriptor.scriptSetup.content.replace(/^import .* from .*$/gm, '')
const js = ts.transpileModule(script, { compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.ESNext } }).outputText
const calls = [], frames = new Map(), handlers = new Map()
let mount, unmount, nextFrame = 0, chartDisposed = false
const props = reactive({ history: true, option: { __height: 280, animation: false, grid: { bottom: 36 }, xAxis: { type: 'category', data: ['10:00', '10:01', '10:02', '10:03'] }, yAxis: { type: 'value' }, series: [{ id: 'speed', type: 'line', data: [1, 2, 3, 4] }] } })
const chart = { setOption: value => calls.push(value), on: (event, fn) => handlers.set(event, fn), off: event => handlers.delete(event), resize() {}, dispose() { chartDisposed = true } }
globalThis.__historyTest = {
  computed, ref, watch, theme: ref('dark'), onMounted: fn => { mount = fn }, onUnmounted: fn => { unmount = fn },
  echarts: { use() {}, init: () => chart }, defineProps: () => props,
  BarChart: {}, LineChart: {}, PieChart: {}, DataZoomComponent: {}, GridComponent: {}, LegendComponent: {}, TitleComponent: {}, TooltipComponent: {}, CanvasRenderer: {},
}
globalThis.ResizeObserver = class { observe() {} disconnect() {} }
globalThis.matchMedia = () => ({ matches: false })
globalThis.requestAnimationFrame = fn => { frames.set(++nextFrame, fn); return nextFrame }
globalThis.cancelAnimationFrame = id => frames.delete(id)
const flush = () => { for (const [id, fn] of frames) { frames.delete(id); fn() } }
const scope = effectScope()
let component
await scope.run(async () => {
  component = await import(`data:text/javascript;base64,${Buffer.from(`const { computed, ref, watch, theme, onMounted, onUnmounted, echarts, defineProps, BarChart, LineChart, PieChart, DataZoomComponent, GridComponent, LegendComponent, TitleComponent, TooltipComponent, CanvasRenderer } = globalThis.__historyTest;\n${js}\nexport { returnToLive, browsing };`).toString('base64')}`)
})
mount()
assert.equal(calls[0].animation, false, 'Explicitly disabled animation must stay disabled')
assert.equal(calls[0].grid.bottom, 72, 'Reserve room for the slider')
assert.equal(calls[0].dataZoom.length, 2, 'Provide both slider and chart dragging')
props.option = { ...props.option, series: [{ id: 'speed', type: 'line', data: [2, 3, 4, 5] }] }
await nextTick()
assert.equal(frames.size, 1)
handlers.get('datazoom')()
flush()
assert.equal(calls.length, 1, 'Dragging cancels an already queued live update')
for (let i = 0; i < 3; i++) { props.option = { ...props.option, series: [{ id: 'speed', type: 'line', data: [i, 6, 7, 8] }] }; await nextTick(); flush() }
assert.equal(calls.length, 1, 'New samples must not change the historical dataset while browsing')
component.returnToLive()
assert.equal(component.browsing.value, false)
assert.deepEqual(calls.at(-1).series[0].data, [2, 6, 7, 8], 'Return to live applies the newest buffered samples')
assert.equal(calls.at(-1).dataZoom[0].end, 100)
props.option = { ...props.option }; await nextTick(); flush()
assert.equal(calls.length, 3, 'Live updates resume')
unmount(); scope.stop()
assert.equal(chartDisposed, true)
assert.equal(handlers.size, 0)

// Exercise the real modular ECharts zoom component as well as Vue's update gate.
echarts.use([LineChart, DataZoomComponent, GridComponent, TooltipComponent, SVGRenderer])
const rendered = echarts.init(null, null, { renderer: 'svg', ssr: true, width: 800, height: 300 })
rendered.setOption(calls[0])
rendered.dispatchAction({ type: 'dataZoom', start: 0, end: 50 })
assert.equal(rendered.getOption().dataZoom[0].end, 50)
assert.equal(rendered.getOption().dataZoom[1].end, 50, 'Slider and inside dragging stay linked')
assert.ok(rendered.renderToSVGString().includes('<path'))
rendered.dispose()
console.log('PASS: animation disabled, real linked timeline zoom, freeze during drag/new samples, return to latest and cleanup.')
