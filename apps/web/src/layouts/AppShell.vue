<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter, RouterLink, RouterView } from 'vue-router'
import { Activity, AlertTriangle, ArrowLeft, BarChart3, Bell, Boxes, ChevronLeft, ChevronRight, Factory, Gauge, Menu, MonitorCog, ShieldAlert, UserRound, X } from '@lucide/vue'
import { useFactoryStore } from '../stores/factory'

const route = useRoute(), router = useRouter(), store = useFactoryStore()
const collapsed = ref(false), mobileOpen = ref(false)
const title = computed(() => String(route.meta.title || '数字工厂'))
const lineMetric = computed(() => store.lineMetrics(store.selectedLine))
const online = computed(() => store.devices.filter(device => device.status !== 'OFFLINE').length)
const total = computed(() => store.devices.length)
const alarms = computed(() => store.alarms.length)
const nav = [
  { to: '/overview', label: '生产总览', icon: Gauge }, { to: '/lines', label: '生产线控制台', icon: Factory },
  { to: '/devices', label: '设备实时数据', icon: MonitorCog }, { to: '/twin', label: '三维数字孪生', icon: Boxes },
  { to: '/safety', label: '安全联锁', icon: ShieldAlert }, { to: '/alarms', label: '告警中心', icon: AlertTriangle },
  { to: '/analytics', label: '统计分析', icon: BarChart3 },
]
onMounted(store.init)
const displayName=computed(()=>localStorage.getItem('dt_user')||'系统用户')
const roleName=computed(()=>({ADMIN:'系统管理员',MAINTAINER:'维护工程师',OPERATOR:'生产操作员'}[localStorage.getItem('dt_role')||'ADMIN']||'访客'))
function goBack(){ if (window.history.length > 1) router.back(); else router.replace('/overview') }
</script>

<template>
  <div class="shell" :class="{ collapsed }">
    <aside class="sidebar" :class="{ open: mobileOpen }">
      <div class="logo"><span><Factory /></span><div><b>恒智数字工厂</b><small>工业物联网（INDUSTRIAL IoT）</small></div><button class="mobile-close" title="关闭导航" @click="mobileOpen=false"><X /></button></div>
      <nav><RouterLink v-for="item in nav" :key="item.to" :to="item.to" @click="mobileOpen=false"><component :is="item.icon" class="icon"/><span>{{ item.label }}</span></RouterLink></nav>
      <div class="sidebar-foot"><div class="connection"><i :class="{ online: store.connected }"></i><span>{{ store.connected ? '实时链路正常' : '正在重新连接' }}</span></div><button title="收起导航" @click="collapsed=!collapsed"><ChevronRight v-if="collapsed"/><ChevronLeft v-else/></button></div>
    </aside>
    <div v-if="mobileOpen" class="scrim" @click="mobileOpen=false"></div>
    <section class="content-shell">
<header class="app-header"><div class="head-left"><button class="menu" title="打开导航" @click="mobileOpen=true"><Menu/></button><div><span>数字孪生制造执行平台</span><h2>{{ title }}</h2></div></div><div class="hud"><div class="hud-chip"><em>设备在线</em><b>{{ online }}<u>/ {{ total }}</u></b></div><div class="hud-chip accent"><em>今日产量</em><b>{{ lineMetric.output }}<u>件</u></b></div><div class="hud-chip"><em>线速度</em><b>{{ lineMetric.speed }}<u>m/s</u></b></div><div class="hud-chip" :class="{warn: alarms > 0}"><em>活动告警</em><b>{{ alarms }}</b></div></div><div class="head-actions"><RouterLink to="/alarms" class="header-icon" title="告警通知"><Bell/><i v-if="store.alarms.length">{{ store.alarms.length }}</i></RouterLink><span class="divider"></span><RouterLink to="/profile" class="user" title="打开个人中心"><span><UserRound/></span><div><b>{{ displayName }}</b><small>{{ roleName }}</small></div></RouterLink><button class="header-icon" title="返回上一级" @click="goBack"><ArrowLeft/></button></div></header>
      <div class="system-strip"><span><Activity/> 实时数据总线</span><b>{{ store.connected ? '已连接' : '连接中' }}</b><time>{{ new Date().toLocaleDateString('zh-CN') }}</time></div>
      <RouterView />
    </section>
  </div>
</template>

<style scoped>
.shell{min-height:100vh}.sidebar{position:fixed;inset:0 auto 0 0;width:224px;background:var(--nav);color:#d8e7e8;z-index:20;display:flex;flex-direction:column;transition:.2s}.logo{height:76px;padding:0 18px;display:flex;align-items:center;gap:11px;border-bottom:1px solid #244147}.logo>span{width:36px;height:36px;display:grid;place-items:center;background:#0b777a;color:white;border-radius:4px}.logo svg{width:21px}.logo b,.logo small{display:block;white-space:nowrap}.logo b{font-size:15px}.logo small{font-size:9px;color:#769a9d;margin-top:4px}.mobile-close{display:none}.sidebar nav{padding:17px 10px;flex:1}.sidebar nav a{height:46px;padding:0 13px;display:flex;align-items:center;gap:12px;color:#94b0b2;text-decoration:none;border-radius:4px;font-size:13px;margin-bottom:3px}.sidebar nav a:hover{background:#17383c;color:#fff}.sidebar nav a.router-link-active{background:#0c696c;color:#fff;box-shadow:inset 3px 0 #59d1c6}.sidebar-foot{height:64px;padding:0 13px;display:flex;align-items:center;justify-content:space-between;border-top:1px solid #244147}.connection{display:flex;align-items:center;gap:8px;font-size:11px;color:#8aa9ab}.connection i{width:7px;height:7px;border-radius:50%;background:#cb7e32}.connection i.online{background:#36c895}.sidebar-foot button,.mobile-close{border:0;background:transparent;color:#79999b;cursor:pointer}.sidebar-foot svg{width:17px}.content-shell{margin-left:224px;min-width:0;transition:.2s}.app-header{height:70px;padding:0 25px;background:#fff;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between}.head-left{display:flex;align-items:center;gap:13px}.head-left span{font-size:10px;color:#7a8b94}.head-left h2{font-size:16px;margin:3px 0 0}.menu{display:none}.head-actions{display:flex;align-items:center;gap:13px}.header-icon{position:relative;width:34px;height:34px;border:0;background:transparent;color:#61747e;display:grid;place-items:center;cursor:pointer;text-decoration:none}.header-icon svg{width:18px}.header-icon i{position:absolute;right:1px;top:0;min-width:15px;height:15px;padding:0 3px;border-radius:8px;background:var(--red);color:#fff;font-size:9px;font-style:normal;display:grid;place-items:center}.divider{height:24px;border-left:1px solid var(--line)}.user{display:flex;align-items:center;gap:9px}.user>span{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:#e8f1f1;color:var(--teal)}.user svg{width:17px}.user b,.user small{display:block}.user b{font-size:12px}.user small{font-size:9px;color:#839199;margin-top:3px}.system-strip{height:29px;padding:0 26px;background:#f7f9fa;border-bottom:1px solid #e2e8eb;display:flex;align-items:center;gap:9px;font-size:9px;color:#7b8c94}.system-strip span{display:flex;align-items:center;gap:5px}.system-strip svg{width:12px}.system-strip b{color:var(--green)}.system-strip time{margin-left:auto}.collapsed .sidebar{width:66px}.collapsed .logo{padding:0 15px}.collapsed .logo>div,.collapsed nav span,.collapsed .connection{display:none}.collapsed .sidebar nav a{justify-content:center;padding:0}.collapsed .content-shell{margin-left:66px}.scrim{display:none}@media(max-width:800px){.sidebar{transform:translateX(-100%);width:224px}.sidebar.open{transform:none}.content-shell,.collapsed .content-shell{margin-left:0}.menu{display:grid;place-items:center;width:34px;height:34px;border:0;background:transparent}.menu svg{width:20px}.mobile-close{display:block;margin-left:auto}.scrim{display:block;position:fixed;inset:0;background:#06111388;z-index:15}.user>div,.divider{display:none}.app-header{padding:0 13px}.system-strip{padding:0 15px}}
.user{text-decoration:none;color:inherit;padding:5px 7px;border-radius:4px}.user:hover{background:#f0f5f5}
</style>

<style scoped>
/* —— v2 视觉：悬浮玻璃侧栏 + 玻璃页头 —— */
.sidebar{
  inset:14px auto 14px 14px;width:230px;border-radius:26px;
  background:linear-gradient(172deg,rgba(10,46,52,.95),rgba(5,27,32,.97));
  border:1px solid rgba(255,255,255,.10);
  box-shadow:0 34px 70px -34px rgba(3,22,27,.85),0 1px 0 rgba(255,255,255,.10) inset;
  backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);
  transition:width .22s ease,transform .24s ease;
}
.logo{height:84px;padding:0 18px;gap:12px;border-bottom:1px solid rgba(255,255,255,.08)}
.logo>span{
  width:40px;height:40px;border-radius:14px;
  background:linear-gradient(145deg,#14a8a3,#087376);color:#fff;
  box-shadow:0 10px 22px -12px rgba(20,190,180,.9),0 1px 0 rgba(255,255,255,.28) inset;
}
.logo b{font-size:15.5px;letter-spacing:.01em}
.logo small{font-size:8.5px;letter-spacing:.18em;color:#6f9a9c;text-transform:uppercase}
.sidebar nav{padding:14px 12px;display:flex;flex-direction:column;gap:4px}
.sidebar nav a{
  height:47px;padding:0 14px;border-radius:13px;font-size:13px;color:#9dbabc;
  transition:background .18s ease,color .18s ease,box-shadow .18s ease;
}
.sidebar nav a svg{width:18px;height:18px;opacity:.9}
.sidebar nav a:hover{background:rgba(255,255,255,.07);color:#f2fbfb}
.sidebar nav a.router-link-active{
  background:linear-gradient(100deg,rgba(24,168,160,.95),rgba(9,112,116,.92));
  color:#fff;box-shadow:0 12px 24px -14px rgba(20,190,180,.95),0 1px 0 rgba(255,255,255,.20) inset;
}
.sidebar-foot{height:70px;padding:0 14px;border-top:1px solid rgba(255,255,255,.08)}
.connection{font-size:10.5px;color:#8fb0b2;gap:8px;padding:7px 10px;border-radius:11px;background:rgba(255,255,255,.05)}
.connection i{width:7px;height:7px;box-shadow:0 0 0 3px rgba(203,126,50,.16)}
.connection i.online{background:#3dd39b;box-shadow:0 0 0 3px rgba(61,211,155,.18)}
.sidebar-foot button{width:30px;height:30px;border-radius:9px;display:grid;place-items:center}
.sidebar-foot button:hover{background:rgba(255,255,255,.08);color:#eaf6f6}

.content-shell{margin-left:258px;padding:14px 16px 0 0;transition:margin .22s ease,padding .22s ease}
.app-header{
  position:sticky;top:14px;z-index:6;height:68px;padding:0 20px;border-radius:20px;
  background:rgba(255,255,255,.62);border:1px solid rgba(255,255,255,.75);
  box-shadow:0 1px 1px rgba(255,255,255,.8) inset,0 18px 36px -30px rgba(9,38,44,.55);
  backdrop-filter:blur(18px) saturate(1.2);-webkit-backdrop-filter:blur(18px) saturate(1.2);
}
.head-left span{font-size:9.5px;letter-spacing:.16em;text-transform:uppercase;color:#7d8f97}
.head-left h2{font-size:17px;margin:4px 0 0;letter-spacing:-.01em}
.hud{display:flex;align-items:center;justify-content:center;gap:8px;flex:1;min-width:0;overflow:hidden;padding:0 14px}
.hud-chip{display:flex;align-items:baseline;gap:6px;height:34px;padding:0 11px;border-radius:9px;background:rgba(255,255,255,.52);border:1px solid rgba(12,48,56,.07);white-space:nowrap}
.hud-chip em{font-style:normal;font-size:9.5px;letter-spacing:.06em;color:var(--muted-2);text-transform:uppercase}
.hud-chip b{font-family:var(--font-mono);font-size:13px;font-weight:650;color:var(--ink);font-variant-numeric:tabular-nums}
.hud-chip b u{text-decoration:none;font-size:9px;color:var(--muted);margin-left:2px;font-family:var(--font-sans)}
.hud-chip.accent b{color:var(--teal-strong)}
.hud-chip.warn{background:rgba(205,66,80,.07);border-color:rgba(205,66,80,.16)}
.hud-chip.warn b{color:var(--red)}
.head-actions{gap:10px}
.header-icon{width:38px;height:38px;border-radius:12px;transition:background .18s ease,color .18s ease}
.header-icon:hover{background:rgba(12,48,56,.06);color:var(--teal-strong)}
.header-icon i{top:2px;right:2px;min-width:16px;height:16px;border-radius:var(--pill);font-size:9px;box-shadow:0 2px 6px rgba(205,66,80,.45)}
.divider{height:26px;border-color:rgba(12,48,56,.10)}
.user{gap:10px;padding:5px 12px 5px 6px;border-radius:var(--pill);border:1px solid rgba(12,48,56,.08);background:rgba(255,255,255,.5);transition:background .18s ease}
.user:hover{background:rgba(255,255,255,.85)}
.user>span{width:32px;height:32px;border-radius:50%;background:linear-gradient(145deg,#dff1ee,#c3e4df);color:var(--teal-strong)}
.user b{font-size:12px}
.user small{font-size:9px;color:#7f9199}
.system-strip{
  height:34px;margin:10px 2px 0;padding:0 14px;border-radius:12px;
  background:rgba(255,255,255,.42);border:1px solid rgba(255,255,255,.62);
  backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);
  font-size:9.5px;color:#71848c;letter-spacing:.02em;
}
.system-strip span{gap:6px}
.system-strip b{color:var(--green);font-weight:650}
.system-strip time{font-variant-numeric:tabular-nums}

.collapsed .sidebar{width:76px}
.collapsed .logo{padding:0 18px}
.collapsed .content-shell{margin-left:104px}
.collapsed .sidebar nav a{justify-content:center;padding:0}

@media(max-width:1400px){.hud-chip:nth-child(3){display:none}}
@media(max-width:1180px){.hud{display:none}}
@media(max-width:800px){
  .sidebar{inset:10px auto 10px -260px;border-radius:22px;width:228px;transform:none}
  .sidebar.open{left:10px;transform:none}
  .content-shell,.collapsed .content-shell{margin-left:0;padding:10px 10px 0}
  .app-header{top:10px;height:62px;padding:0 14px;border-radius:17px}
  .system-strip{margin-top:8px}
  .head-left{min-width:0}
  .head-left h2{font-size:16px;white-space:nowrap}
  .head-actions{gap:4px;flex:none}
  .user{padding:0;border:0;background:transparent}
  .user:hover{background:transparent}
  .menu{display:grid;place-items:center;width:36px;height:36px;border:0;border-radius:11px;background:rgba(12,48,56,.05);color:var(--ink-soft)}
}
@media(max-width:520px){
  .head-left span{display:none}
  .head-actions .header-icon:last-child{display:none}
  .app-header{padding:0 10px}
  .content-shell,.collapsed .content-shell{padding:8px 8px 0}
  .system-strip{padding:0 10px;font-size:9px}
  .head-left h2{font-size:15px}
}
</style>
