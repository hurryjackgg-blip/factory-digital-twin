import { computed, onMounted, ref } from 'vue'
import { api } from './api'
import { useFactoryStore, type TelemetryHistoryPoint } from '../stores/factory'

export function telemetryTime(value: string): number {
  let text = value.trim().replace(' ', 'T')
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?$/.test(text)) text += '+08:00'
  return Date.parse(text)
}
export type ProductionPoint = { time: number; count: number }
export function productionPoints(histories: TelemetryHistoryPoint[][]): ProductionPoint[] {
  const rows = histories.flatMap((history, source) => history.map(point => ({source, time: telemetryTime(point.timestamp), count: point.metrics.productCount})))
    .filter(row => Number.isFinite(row.time) && typeof row.count === 'number' && Number.isFinite(row.count))
    .sort((a,b) => a.time-b.time)
  const latest = new Map<number, {time:number;count:number}>(), points = new Map<number, ProductionPoint>()
  for (const row of rows) {
    latest.set(row.source, row)
    if (latest.size !== histories.length || [...latest.values()].some(value => row.time-value.time>8000)) continue
    const time = Math.floor(row.time/1000)*1000
    points.set(time, {time,count:[...latest.values()].reduce((sum,value)=>sum+value.count,0)})
  }
  return [...points.values()]
}
export function minuteProduction(points: ProductionPoint[]): ProductionPoint[] {
  const minutes = new Map<number,number>()
  points.forEach((point,index) => {
    if (!index) return
    const previous=points[index-1], delta=point.count-previous.count
    if (delta<0 || point.time-previous.time>8000 || point.time<=previous.time) return
    const time=Math.floor(point.time/60000)*60000
    minutes.set(time,(minutes.get(time)||0)+delta)
  })
  return [...minutes].map(([time,count])=>({time,count}))
}
export function useProductionHistory() {
  const store = useFactoryStore(), fetched = ref<Record<string, TelemetryHistoryPoint[]>>({})
  const loading = ref(false), error = ref('')
  const codes = ['PACKER_001', 'PACKER_002']
  async function refresh() {
    loading.value=true; error.value=''
    const result=await Promise.allSettled(codes.map(async code=>{
      const response=await api.get(`/api/telemetry/${code}`,{params:{limit:500}})
      return [code,response.data.map((row:{collectedAt:string;status:string;payload:string})=>{
        let metrics:Record<string,unknown>={}
        try{metrics=JSON.parse(row.payload)}catch{/* Invalid payloads do not become chart points. */}
        return {timestamp:row.collectedAt,status:row.status,metrics}
      })] as const
    }))
    for(const value of result)if(value.status==='fulfilled')fetched.value[value.value[0]]=value.value[1]
    if(result.some(value=>value.status==='rejected'))error.value='部分历史数据未能读取，当前仅显示已收到的真实采样'
    loading.value=false
  }
  const points=computed(()=>productionPoints(codes.map(code=>[...(fetched.value[code]||[]),...(store.telemetryHistory[code]||[])])))
  const increase=computed(()=>minuteProduction(points.value).reduce((sum,point)=>sum+point.count,0))
  onMounted(refresh)
  return {points,increase,loading,error,refresh}
}
