<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter, RouterLink, RouterView } from 'vue-router'
import { Activity, AlertTriangle, ArrowLeft, BarChart3, Bell, Boxes, ChevronLeft, ChevronRight, Factory, Gauge, Menu, MonitorCog, Moon, ShieldAlert, Sun, UserRound, X } from '@lucide/vue'
import { useFactoryStore } from '../stores/factory'
import { useTheme } from '../composables/useTheme'
import { CONTINUOUS_LINE } from '../data/continuousFactory'

const route = useRoute(), router = useRouter(), store = useFactoryStore()
const { isLight, toggleTheme } = useTheme()
const collapsed = ref(false), mobileOpen = ref(false)
const retrying = ref(false)
async function retryBackend() {
  retrying.value = true
  try { await store.reloadDevices() } finally { retrying.value = false }
}
const now = ref(new Date())
let clock: ReturnType<typeof setInterval> | undefined
const latestTelemetry = computed(() => Math.max(0, ...store.devices.map(device => Date.parse(device.timestamp) || 0)))
const fresh = computed(() => latestTelemetry.value > 0 && now.value.getTime() - latestTelemetry.value <= 8000)
const dateText = computed(() => now.value.toLocaleDateString('zh-CN', { month:'2-digit', day:'2-digit', weekday:'short' }))
const timeText = computed(() => now.value.toLocaleTimeString('zh-CN', {hour12:false}))
const groupName = computed(() => ['/overview','/twin','/lines','/devices'].includes(route.path) ? '生产运营' : '运行保障')
const title = computed(() => String(route.meta.title || '数字工厂'))
const nav = [
  { to: '/overview', label: '生产总览', icon: Gauge }, { to: '/lines', label: '生产线控制台', icon: Factory },
  { to: '/devices', label: '设备实时数据', icon: MonitorCog }, { to: '/twin', label: '三维数字孪生', icon: Boxes },
  { to: '/safety', label: '安全联锁', icon: ShieldAlert }, { to: '/alarms', label: '告警中心', icon: AlertTriangle },
  { to: '/analytics', label: '统计分析', icon: BarChart3 },
]
onMounted(store.init)
onMounted(() => { clock = setInterval(() => { now.value = new Date() }, 1000) })
onUnmounted(() => { if (clock) clearInterval(clock) })
watch(() => route.path, () => { mobileOpen.value = false })
const displayName=computed(()=>localStorage.getItem('dt_user')||'系统用户')
const roleName=computed(()=>({ADMIN:'系统管理员',MAINTAINER:'维护工程师',OPERATOR:'生产操作员'}[localStorage.getItem('dt_role')||'ADMIN']||'访客'))
function goBack(){ if (window.history.length > 1) router.back(); else router.replace('/overview') }
</script>

<template>
  <div class="shell" :class="{ collapsed }">
    <aside class="sidebar" :class="{ open: mobileOpen }">
      <div class="logo"><span><Factory /></span><div><b>恒智数字工厂</b><small>HENGZHI · DIGITAL TWIN</small></div><button class="mobile-close" title="关闭导航" @click="mobileOpen=false"><X /></button></div>
      <nav><template v-for="(item,index) in nav" :key="item.to"><p v-if="index===0||index===4" class="nav-section">{{ index===0?'生产运营':'运行保障' }}</p><RouterLink :to="item.to" :title="item.label" @click="mobileOpen=false"><component :is="item.icon" class="icon"/><span>{{ item.label }}</span></RouterLink></template></nav>
      <div class="sidebar-line"><b>精密机电连续制造线</b><small><i :class="{online:fresh}"></i>{{fresh?'设备数据持续接入':'等待设备数据'}}<span>{{store.devices.length}} 台</span></small></div>
      <div class="sidebar-foot"><div class="connection"><i :class="{ online: store.connected }"></i><span>{{ store.connected ? '实时链路正常' : '正在重新连接' }}</span></div><button title="收起导航" @click="collapsed=!collapsed"><ChevronRight v-if="collapsed"/><ChevronLeft v-else/></button></div>
    </aside>
    <div v-if="mobileOpen" class="scrim" @click="mobileOpen=false"></div>
    <section class="content-shell">
<header class="app-header"><div class="head-left"><button class="menu" title="打开导航" @click="mobileOpen=true"><Menu/></button><div class="breadcrumbs"><span>{{groupName}}</span><span class="breadcrumb-slash">/</span><h2>{{ title }}</h2></div></div><div class="head-actions"><div class="header-clock"><b>{{timeText}}</b><small>{{dateText}}</small></div><button class="header-icon theme-toggle" :title="isLight?'切换到夜间模式':'切换到白天模式'" :aria-label="isLight?'切换到夜间模式':'切换到白天模式'" :aria-pressed="isLight" @click="toggleTheme"><Sun v-if="isLight"/><Moon v-else/></button><RouterLink to="/alarms" class="header-icon" title="告警通知"><Bell/><i v-if="store.alarms.length">{{ store.alarms.length }}</i></RouterLink><span class="divider"></span><RouterLink to="/profile" class="user" title="打开个人中心"><span><UserRound/></span><div><b>{{ displayName }}</b><small>{{ roleName }}</small></div></RouterLink><button class="header-icon" title="返回上一级" @click="goBack"><ArrowLeft/></button></div></header>
      <div class="system-strip"><span><Activity/> {{ store.currentLine.name }}</span><span class="strip-split">/</span><b :class="{waiting:!fresh}">{{fresh?'设备遥测在线':store.connected?'总线已连接 · 等待设备遥测':'正在连接实时总线'}}</b><span class="strip-process">{{ CONTINUOUS_LINE.process }}</span></div>
      <div v-if="store.usingFallback" class="fallback-banner"><AlertTriangle/><span><b>后端未连接</b> · 当前显示的是占位设备（非真实遥测），产线状态不可信</span><button type="button" :disabled="retrying" @click="retryBackend">{{ retrying ? '重试中…' : '重试' }}</button></div>
      <RouterView />
    </section>
  </div>
</template>

<style scoped>
.shell{min-height:100vh}.sidebar{position:fixed;inset:0 auto 0 0;width:232px;background:linear-gradient(180deg,#091321,#070e19);color:#d8e7e8;z-index:20;display:flex;flex-direction:column;transition:.2s;border-right:1px solid #1d3246;box-shadow:12px 0 35px rgba(0,0,0,.16)}.sidebar::before{content:"";position:absolute;inset:0;pointer-events:none;background-image:linear-gradient(rgba(64,118,148,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(64,118,148,.045) 1px,transparent 1px);background-size:32px 32px}.logo{position:relative;height:82px;padding:0 19px;display:flex;align-items:center;gap:12px;border-bottom:1px solid #1d3246}.logo::after{content:"";position:absolute;left:19px;bottom:-1px;width:48px;height:2px;background:var(--teal);box-shadow:0 0 10px rgba(39,215,199,.5)}.logo>span{width:39px;height:39px;display:grid;place-items:center;background:rgba(39,215,199,.09);color:var(--teal);border:1px solid rgba(39,215,199,.38);border-radius:2px;box-shadow:inset 0 0 18px rgba(39,215,199,.06)}.logo svg{width:21px}.logo b,.logo small{display:block;white-space:nowrap}.logo b{font-size:15px;letter-spacing:1px;color:#edf8fb}.logo small{font-size:8px;color:#5f8297;margin-top:5px;letter-spacing:.8px}.mobile-close{display:none}.sidebar nav{position:relative;padding:25px 12px;flex:1}.sidebar nav::before{content:"OPERATION CENTER";display:block;padding:0 13px 12px;color:#3f637c;font:8px Consolas;letter-spacing:1.8px}.sidebar nav a{position:relative;height:48px;padding:0 14px;display:flex;align-items:center;gap:12px;color:#7894a9;text-decoration:none;border:1px solid transparent;border-radius:2px;font-size:12px;margin-bottom:5px;transition:.18s}.sidebar nav a:hover{background:rgba(54,111,143,.09);color:#d8edf7;border-color:#1a3549}.sidebar nav a.router-link-active{background:linear-gradient(90deg,rgba(39,215,199,.16),rgba(39,215,199,.035));color:var(--teal);border-color:rgba(39,215,199,.22);box-shadow:inset 3px 0 var(--teal),0 0 20px rgba(39,215,199,.04)}.sidebar nav a.router-link-active::after{content:"";position:absolute;right:11px;width:4px;height:4px;background:var(--teal);box-shadow:0 0 7px var(--teal)}.sidebar-foot{position:relative;height:68px;padding:0 14px;display:flex;align-items:center;justify-content:space-between;border-top:1px solid #1d3246;background:#080f1a}.connection{display:flex;align-items:center;gap:8px;font-size:10px;color:#65849a}.connection i{width:6px;height:6px;border-radius:50%;background:var(--amber)}.connection i.online{background:var(--green);box-shadow:0 0 8px rgba(56,214,159,.7)}.sidebar-foot button,.mobile-close{border:0;background:transparent;color:#58788e;cursor:pointer}.sidebar-foot svg{width:17px}.content-shell{margin-left:232px;min-width:0;transition:.2s}.app-header{height:72px;padding:0 28px;background:rgba(8,17,29,.9);backdrop-filter:blur(16px);border-bottom:1px solid #1d3246;display:flex;align-items:center;justify-content:space-between}.head-left{display:flex;align-items:center;gap:13px}.head-left span{font-size:8px;color:#54748c;letter-spacing:1.4px;text-transform:uppercase}.head-left h2{font-size:15px;margin:5px 0 0;color:#cfe1ec;font-weight:550;letter-spacing:.6px}.menu{display:none}.head-actions{display:flex;align-items:center;gap:12px}.header-icon{position:relative;width:35px;height:35px;border:1px solid #20384c;background:#0c1826;color:#7492a7;display:grid;place-items:center;cursor:pointer;text-decoration:none;border-radius:2px}.header-icon:hover{color:var(--teal);border-color:rgba(39,215,199,.4)}.header-icon svg{width:17px}.header-icon i{position:absolute;right:-4px;top:-5px;min-width:16px;height:16px;padding:0 3px;border-radius:8px;background:var(--red);color:#fff;font-size:9px;font-style:normal;display:grid;place-items:center;box-shadow:0 0 8px rgba(255,102,119,.35)}.divider{height:25px;border-left:1px solid #20364a}.user{display:flex;align-items:center;gap:9px;text-decoration:none;color:inherit;padding:4px 6px;border-radius:2px}.user:hover{background:rgba(39,215,199,.05)}.user>span{width:33px;height:33px;border-radius:2px;display:grid;place-items:center;background:rgba(39,215,199,.08);border:1px solid rgba(39,215,199,.22);color:var(--teal)}.user svg{width:17px}.user b,.user small{display:block}.user b{font-size:11px;color:#d5e6ef}.user small{font-size:8px;color:#5f7f95;margin-top:4px}.system-strip{height:31px;padding:0 28px;background:#09131f;border-bottom:1px solid #182b3e;display:flex;align-items:center;gap:9px;font-size:9px;color:#58788f;letter-spacing:.5px}.system-strip span{display:flex;align-items:center;gap:6px}.system-strip svg{width:12px;color:var(--teal)}.system-strip b{color:var(--green);font-size:9px}.system-strip time{margin-left:auto;font-family:Consolas;color:#6a899e}.collapsed .sidebar{width:68px}.collapsed .logo{padding:0 14px}.collapsed .logo>div,.collapsed nav span,.collapsed .connection{display:none}.collapsed .sidebar nav{padding-inline:10px}.collapsed .sidebar nav a{justify-content:center;padding:0}.collapsed .content-shell{margin-left:68px}.scrim{display:none}@media(max-width:800px){.sidebar{transform:translateX(-100%);width:232px}.sidebar.open{transform:none}.content-shell,.collapsed .content-shell{margin-left:0}.menu{display:grid;place-items:center;width:35px;height:35px;border:1px solid #20384c;background:#0c1826;color:#8aa5b8}.menu svg{width:19px}.mobile-close{display:block;margin-left:auto}.scrim{display:block;position:fixed;inset:0;background:#02060dcc;backdrop-filter:blur(3px);z-index:15}.user>div,.divider{display:none}.app-header{padding:0 14px}.system-strip{padding:0 15px}}
.fallback-banner{display:flex;align-items:center;gap:10px;padding:9px 28px;background:rgba(231,175,77,.1);border-bottom:1px solid rgba(231,175,77,.35);color:#e7af4d;font-size:11px;line-height:1.5}
.fallback-banner svg{width:15px;flex-shrink:0}
.fallback-banner b{color:#f2c66d}
.fallback-banner span{flex:1;min-width:0}
.fallback-banner button{padding:4px 12px;border:1px solid rgba(231,175,77,.55);border-radius:3px;background:transparent;color:#f2c66d;font-size:10px;cursor:pointer}
.fallback-banner button:hover:not(:disabled){background:rgba(231,175,77,.16)}
.fallback-banner button:disabled{opacity:.55;cursor:default}
</style>
