import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'

// Exercise the production history algorithm without mounting Vue or touching APIs.
const source = readFileSync(new URL('../src/services/productionHistory.ts',import.meta.url),'utf8')
const pureSource = source.slice(source.indexOf('export function telemetryTime'),source.indexOf('export function useProductionHistory'))
const js = ts.transpileModule(pureSource,{compilerOptions:{target:ts.ScriptTarget.ES2020,module:ts.ModuleKind.ESNext}}).outputText
const {productionPoints,telemetryTime,minuteProduction} = await import(`data:text/javascript;base64,${Buffer.from(js).toString('base64')}`)
const point=(time,count)=>({timestamp:time,status:'RUNNING',metrics:{productCount:count}})
assert.equal(telemetryTime('2026-11-01T18:00:00'),Date.parse('2026-11-01T10:00:00Z'))
assert.deepEqual(productionPoints([[],[]]),[])
assert.deepEqual(productionPoints([[point('2026-11-01T18:00:00',10)],[]]),[],'One source must not masquerade as whole-line production')
const points=productionPoints([
  [point('2026-11-01T18:00:02',12),point('2026-11-01T18:00:00',10),point('2026-11-01T18:00:02',12)],
  [point('2026-11-01T18:00:00',20),point('2026-11-01T18:00:02',21)]
])
assert.deepEqual(points.map(point=>point.count),[30,33],'Newest values per source, one total per second')
assert.equal(productionPoints([[point('2026-11-01T18:00:00',10)],[point('2026-11-01T18:00:09',20)]]).length,0,'Do not align stale sources')
assert.equal(productionPoints([[point('2026-11-01T18:00:00','bad')],[point('2026-11-01T18:00:00',20)]]).length,0,'Invalid counts do not become zeros')
assert.deepEqual(productionPoints([[point('2026-11-01T18:00:00',10),point('2026-11-01T18:00:01',0)],[point('2026-11-01T18:00:00',20),point('2026-11-01T18:00:01',0)]]).map(point=>point.count),[30,0],'Counter resets remain visible, never synthesized')
const time=telemetryTime('2026-11-01T18:00:00')
assert.deepEqual(minuteProduction([{time,count:30},{time:time+2000,count:33},{time:time+3000,count:0},{time:time+4000,count:2},{time:time+20000,count:20}]),[{time,count:5}],'Only continuous nonnegative increments count; gaps and resets are unknown')
console.log('PASS: measured source alignment, timestamp zones, deduplication, missing/stale sources, counter resets and minute increments.')
