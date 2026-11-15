<script setup lang="ts">
import { computed, ref } from 'vue'
import { Flame, LockKeyhole, Power, RotateCcw, ShieldAlert, Siren, UserRound, Zap } from '@lucide/vue'
import LineSelector from '../components/LineSelector.vue'
import { commandErrorMessage } from '../services/api'
import { metricName, metricUnit, statusLabel, useFactoryStore } from '../stores/factory'
const store = useFactoryStore()
const pending = ref(''), feedback = ref('')
const controller = computed(() => store.safetyController)
const event = computed(() => String(controller.value?.metrics?.safetyEvent || 'NONE'))
const mode = computed(() => String(controller.value?.metrics?.mode || 'AUTO'))
const ack = computed(() => store.lastCommandAck(store.selectedLine))
const role = computed(() => ({ ADMIN:'系统管理员', MAINTAINER:'维护工程师', OPERATOR:'生产操作员' } as Record<string,string>)[localStorage.getItem('dt_role') || 'ADMIN'] || '访客')
const modeDetail = computed(() => ({
  AUTO: { title:'自动模式', speed:'100% 工艺速度', operation:'全线联动生产', interlock:'工艺联锁 + 人身安全保护', note:'启动后各工序按节拍自动运行，单点故障将停止整线。' },
  MANUAL: { title:'手动模式', speed:'最高 8% 低速点动', operation:'只能点动当前工艺允许的下一工序', interlock:'工艺顺序联锁 + 人身安全保护全部有效', note:'整线不能自动启动；必须按上料→输送→压印→质检→称重→分拣→包装顺序逐段确认，不能跳过或反向点动。' },
  MAINTENANCE: { title:'检修模式', speed:'最高 20% 检修限速', operation:'维护工程师单机检修点动', interlock:'可解除部分工艺联锁，人身保护不可旁路', note:'仅维护工程师或管理员可用；允许空载排障和机构测试，但急停、光栅、漏电、消防保护永久有效。' },
}[mode.value] || { title:mode.value, speed:'--', operation:'--', interlock:'--', note:'' }))
const eventLabel: Record<string,string> = { NONE:'安全系统正常', FOREIGN_OBJECT:'异物侵入', HUMAN_INTRUSION:'人员进入危险区', FIRE:'火灾联锁', POWER_LOSS:'市电失电', VOLTAGE_SAG:'电压骤降', LEAKAGE:'漏电保护' }
const sensorLabel: Record<string,string> = { PHOTOELECTRIC:'异物光电', PRESSURE:'皮带压力', METAL_DETECTOR:'金属探测', LIGHT_CURTAIN:'安全光栅', SMOKE:'烟感', HEAT:'温感', GAS:'可燃气体', POWER_MONITOR:'供电质量', LEAKAGE:'漏电保护', SAFETY_PLC:'安全PLC' }
async function command(name:string){ pending.value=name; feedback.value='正在下发安全控制指令'; try { await store.command(store.selectedLine, name); feedback.value = name==='SAFETY_RESET'?'安全联锁已复位，等待人工启动':'控制指令已发送' } catch (error) { feedback.value=commandErrorMessage(error, '安全指令发送失败，请检查安全联锁状态') } finally { pending.value='' } }
const enumLabels: Record<string,string> = { AUTO:'自动模式', MANUAL:'手动模式', MAINTENANCE:'检修模式', NONE:'无异常', P1:'P1·最高', P2:'P2·高', P3:'P3·中', P4:'P4·低', 'Type 4':'4级安全光栅' }
const readable = (value:any, key:string, type:string) => typeof value === 'boolean' ? (value ? '是' : '否') : enumLabels[String(value)] || `${value}${metricUnit(key,type) ? ` ${metricUnit(key,type)}` : ''}`
</script>
<template><div class="page"><div class="page-head"><div><h1>安全联锁中心</h1><p>异物、人身、火灾、供电和漏电保护的统一监控与处置</p></div><LineSelector/></div><section class="safety-banner panel" :class="{danger:event!=='NONE'}"><div><span class="eyebrow">安全 PLC（SAFETY PLC）· {{ store.currentLine.displayCode }}</span><h2><ShieldAlert/> {{ eventLabel[event] || event }}</h2><p>{{ controller?.metrics?.cause || '等待安全 PLC 遥测' }}</p></div><div class="banner-state"><span :class="['status',controller?.status]">{{ statusLabel(controller?.status) }}</span><b>{{ controller?.metrics?.interlockActive?'联锁已动作':'联锁待命' }}</b></div></section><section class="safety-grid"><article v-for="device in store.safetyDevices" :key="device.deviceCode" class="panel sensor-card"><header><span class="sensor-icon"><Flame v-if="['SMOKE','HEAT','GAS'].includes(device.deviceType)"/><Zap v-else-if="device.deviceType==='POWER_MONITOR'"/><LockKeyhole v-else-if="device.deviceType==='LIGHT_CURTAIN'||device.deviceType==='LEAKAGE'"/><ShieldAlert v-else/></span><div><b>{{ sensorLabel[device.deviceType] || device.deviceName }}</b><small>{{ device.deviceCode }}</small></div><span :class="['status',device.status]">{{ statusLabel(device.status) }}</span></header><div class="sensor-metrics"><div v-for="(value,key) in device.metrics" :key="key"><span>{{ metricName(String(key)) }}</span><b>{{ readable(value,key,device.deviceType) }}</b></div></div></article></section><section class="split safety-bottom"><div class="panel"><div class="panel-head"><h2>安全动作与运行模式</h2><span>角色：{{ role }}</span></div><div class="safety-actions"><div class="mode-row"><b>运行模式</b><button :class="['btn',{selected:mode==='AUTO'}]" :disabled="!!pending" @click="command('MODE_AUTO')">自动</button><button :class="['btn',{selected:mode==='MANUAL'}]" :disabled="!!pending" @click="command('MODE_MANUAL')">手动</button><button :class="['btn',{selected:mode==='MAINTENANCE'}]" :disabled="!!pending" @click="command('MODE_MAINTENANCE')">检修</button></div><div class="mode-detail"><b>{{ modeDetail.title }} · {{ modeDetail.speed }}</b><dl><div><dt>操作方式</dt><dd>{{ modeDetail.operation }}</dd></div><div><dt>联锁范围</dt><dd>{{ modeDetail.interlock }}</dd></div></dl><p>{{ modeDetail.note }}</p></div><div class="action-row"><button class="btn danger" :disabled="!!pending" @click="command('FOREIGN_OBJECT')"><ShieldAlert/>模拟异物</button><button class="btn danger" :disabled="!!pending" @click="command('HUMAN_INTRUSION')"><UserRound/>模拟光栅</button><button class="btn danger" :disabled="!!pending" @click="command('FIRE')"><Siren/>模拟火灾</button><button class="btn" :disabled="!!pending" @click="command('POWER_LOSS')"><Power/>模拟失电</button><button class="btn" :disabled="!!pending" @click="command('VOLTAGE_SAG')"><Zap/>模拟电压骤降</button><button class="btn" :disabled="!!pending" @click="command('LEAKAGE')"><Zap/>模拟漏电</button><button class="btn primary" :disabled="!!pending||event==='NONE'" @click="command('SAFETY_RESET')"><RotateCcw/>人工复位</button></div><p class="feedback">{{ feedback || '安全联锁优先于普通生产命令，任何异常均需要人工确认后复位' }}<b v-if="ack">最近指令 {{ ack.command }}：{{ ack.accepted ? '已执行' : '被拒绝' }} · {{ ack.reason }}</b></p></div></div><div class="panel response-card"><div class="panel-head"><h2>处置策略</h2><span>安全优先级</span></div><ol><li><b>P1 人身/火灾/漏电</b><span>立即急停 · 切断主电源 · 声光报警 · 人工复位</span></li><li><b>P2 异物/供电异常</b><span>停机 · 保存状态 · UPS/排障 · 禁止自动重启</span></li><li><b>P3/P4 设备告警</b><span>按工艺降级运行，通知操作员或维护工程师</span></li></ol></div></section></div></template>
<style scoped>.safety-banner{padding:20px 22px;display:flex;justify-content:space-between;align-items:center;border-left:4px solid var(--green)}.safety-banner.danger{border-left-color:var(--red);background:#fff8f8}.safety-banner h2{display:flex;align-items:center;gap:8px;font-size:20px;margin:5px 0}.safety-banner h2 svg{width:20px}.safety-banner p{font-size:11px;color:var(--muted);margin:0}.banner-state{text-align:right}.banner-state b,.banner-state span{display:block;margin-bottom:6px}.safety-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-top:14px}.sensor-card{padding:14px}.sensor-card header{display:flex;align-items:center;gap:8px}.sensor-card header>.status{margin-left:auto;font-size:9px}.sensor-icon{width:31px;height:31px;display:grid;place-items:center;background:#eef7f6;color:var(--teal);border-radius:4px}.sensor-icon svg{width:17px}.sensor-card b,.sensor-card small{display:block}.sensor-card b{font-size:11px}.sensor-card small{font:9px Consolas;color:var(--muted);margin-top:4px}.sensor-metrics{margin-top:12px}.sensor-metrics div{display:flex;justify-content:space-between;padding:6px 0;border-top:1px solid #edf1f3}.sensor-metrics span{font-size:9px;color:var(--muted)}.sensor-metrics b{font-size:10px}.safety-bottom{margin-top:14px}.safety-actions{padding:18px}.mode-row,.action-row{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.mode-row{padding-bottom:15px;border-bottom:1px solid var(--line)}.mode-row>b{font-size:11px;margin-right:8px}.mode{padding:6px 9px;background:#eaf5f4;color:var(--teal);font-size:10px}.action-row{padding-top:15px}.feedback{font-size:10px;color:var(--muted);background:#f4f7f8;padding:10px;margin:15px 0 0}.response-card ol{margin:0;padding:14px 28px}.response-card li{padding:10px 0;border-bottom:1px solid #edf1f3}.response-card b,.response-card span{display:block}.response-card b{font-size:11px}.response-card span{font-size:10px;color:var(--muted);margin-top:4px}@media(max-width:1100px){.safety-grid{grid-template-columns:repeat(3,1fr)}}@media(max-width:680px){.safety-grid{grid-template-columns:1fr 1fr}.safety-banner{display:block}.banner-state{text-align:left;margin-top:14px}}
.mode-row .selected{border-color:var(--teal);color:var(--teal);background:#eaf5f4}.mode-detail{padding:12px 13px;background:#f4f8f8;border-left:3px solid var(--teal)}.mode-detail>b{font-size:12px}.mode-detail dl{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:11px 0}.mode-detail dl div{padding-top:7px;border-top:1px solid #dce6e7}.mode-detail dt{font-size:9px;color:var(--muted)}.mode-detail dd{font-size:10px;margin:4px 0 0}.mode-detail p{font-size:10px;color:var(--muted);line-height:1.5;margin:0}@media(max-width:680px){.mode-detail dl{grid-template-columns:1fr}}
</style>

<style scoped>
/* —— v2 视觉：安全横幅与传感器卡片 —— */
.safety-banner{padding:24px 26px;border-left:3px solid rgba(13,148,102,.65);background:linear-gradient(120deg,rgba(255,255,255,.9),rgba(237,249,245,.62) 55%,rgba(255,255,255,.72))}
.safety-banner.danger{border-left-color:rgba(205,66,80,.7);background:linear-gradient(120deg,rgba(255,255,255,.92),rgba(253,240,241,.7) 55%,rgba(255,255,255,.74))}
.safety-banner h2{font-size:23px;margin:7px 0 6px;letter-spacing:-.015em}
.safety-banner p{font-size:11.5px}
.banner-state b{font-size:15px;margin-top:4px}
.banner-state .status{margin-bottom:8px}
.safety-grid{grid-template-columns:repeat(5,minmax(0,1fr));gap:14px;margin-top:16px;align-items:start}
.sensor-card{padding:16px;border-radius:var(--radius-lg);transition:transform .18s ease,box-shadow .18s ease}
.sensor-card:hover{transform:translateY(-2px);box-shadow:var(--shadow-md)}
.sensor-card header{gap:10px;position:relative;padding-right:56px;min-height:38px}
.sensor-card header>.status{position:absolute;right:0;top:3px;margin-left:0}
.sensor-icon{width:36px;height:36px;border-radius:12px;background:linear-gradient(150deg,rgba(11,139,140,.16),rgba(11,139,140,.06));color:var(--teal);box-shadow:0 1px 0 rgba(255,255,255,.7) inset}
.sensor-icon svg{width:18px}
.sensor-card b{font-size:11.5px}
.sensor-card small{font-size:9px;margin-top:5px}
.sensor-metrics{margin-top:13px}
.sensor-metrics div{padding:7px 0;border-top:1px solid rgba(12,48,56,.06)}
.sensor-metrics span{font-size:9.5px}
.sensor-metrics b{font-size:10.5px;font-variant-numeric:tabular-nums}
.safety-bottom{margin-top:16px}
.mode-row{padding-bottom:17px;border-bottom:1px solid rgba(12,48,56,.07)}
.mode-row>b{font-size:11.5px;margin-right:10px}
.mode-row .selected{border-color:rgba(11,139,140,.45);color:var(--teal-strong);background:linear-gradient(150deg,rgba(11,139,140,.16),rgba(255,255,255,.7))}
.mode-detail{margin-top:15px;padding:15px 16px;border-left:3px solid rgba(11,139,140,.5);border-radius:0 14px 14px 0;background:linear-gradient(150deg,rgba(11,139,140,.09),rgba(255,255,255,.45))}
.mode-detail>b{font-size:12.5px}
.mode-detail dl div{border-top:1px solid rgba(12,48,56,.08)}
.mode-detail p{font-size:10.5px;line-height:1.6}
.banner-state .status{display:inline-flex;width:auto;margin-bottom:8px}
.feedback{border-radius:12px;border:1px dashed rgba(12,48,56,.14);background:rgba(255,255,255,.42)}
@media(max-width:1100px){.safety-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:680px){
  .safety-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
  .safety-banner{display:block;padding:20px}
  .banner-state{text-align:left;margin-top:14px}
  .banner-state b{font-size:14px}
  .sensor-card{padding:14px}
}
@media(max-width:430px){.safety-grid{grid-template-columns:1fr}}
</style>

