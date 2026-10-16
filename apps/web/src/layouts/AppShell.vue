<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter, RouterLink, RouterView } from 'vue-router'
import { Activity, AlertTriangle, ArrowLeft, BarChart3, Bell, Boxes, ChevronLeft, ChevronRight, Factory, Gauge, Menu, MonitorCog, ShieldAlert, UserRound, X } from '@lucide/vue'
import { useFactoryStore } from '../stores/factory'

const route = useRoute(), router = useRouter(), store = useFactoryStore()
const collapsed = ref(false), mobileOpen = ref(false)
const title = computed(() => String(route.meta.title || '数字工厂'))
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
<header class="app-header"><div class="head-left"><button class="menu" title="打开导航" @click="mobileOpen=true"><Menu/></button><div><span>数字孪生制造执行平台</span><h2>{{ title }}</h2></div></div><div class="head-actions"><RouterLink to="/alarms" class="header-icon" title="告警通知"><Bell/><i v-if="store.alarms.length">{{ store.alarms.length }}</i></RouterLink><span class="divider"></span><RouterLink to="/profile" class="user" title="打开个人中心"><span><UserRound/></span><div><b>{{ displayName }}</b><small>{{ roleName }}</small></div></RouterLink><button class="header-icon" title="返回上一级" @click="goBack"><ArrowLeft/></button></div></header>
      <div class="system-strip"><span><Activity/> 实时数据总线</span><b>{{ store.connected ? '已连接' : '连接中' }}</b><time>{{ new Date().toLocaleDateString('zh-CN') }}</time></div>
      <RouterView />
    </section>
  </div>
</template>

<style scoped>
.shell{min-height:100vh}.sidebar{position:fixed;inset:0 auto 0 0;width:224px;background:var(--nav);color:#d8e7e8;z-index:20;display:flex;flex-direction:column;transition:.2s}.logo{height:76px;padding:0 18px;display:flex;align-items:center;gap:11px;border-bottom:1px solid #244147}.logo>span{width:36px;height:36px;display:grid;place-items:center;background:#0b777a;color:white;border-radius:4px}.logo svg{width:21px}.logo b,.logo small{display:block;white-space:nowrap}.logo b{font-size:15px}.logo small{font-size:9px;color:#769a9d;margin-top:4px}.mobile-close{display:none}.sidebar nav{padding:17px 10px;flex:1}.sidebar nav a{height:46px;padding:0 13px;display:flex;align-items:center;gap:12px;color:#94b0b2;text-decoration:none;border-radius:4px;font-size:13px;margin-bottom:3px}.sidebar nav a:hover{background:#17383c;color:#fff}.sidebar nav a.router-link-active{background:#0c696c;color:#fff;box-shadow:inset 3px 0 #59d1c6}.sidebar-foot{height:64px;padding:0 13px;display:flex;align-items:center;justify-content:space-between;border-top:1px solid #244147}.connection{display:flex;align-items:center;gap:8px;font-size:11px;color:#8aa9ab}.connection i{width:7px;height:7px;border-radius:50%;background:#cb7e32}.connection i.online{background:#36c895}.sidebar-foot button,.mobile-close{border:0;background:transparent;color:#79999b;cursor:pointer}.sidebar-foot svg{width:17px}.content-shell{margin-left:224px;min-width:0;transition:.2s}.app-header{height:70px;padding:0 25px;background:#fff;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between}.head-left{display:flex;align-items:center;gap:13px}.head-left span{font-size:10px;color:#7a8b94}.head-left h2{font-size:16px;margin:3px 0 0}.menu{display:none}.head-actions{display:flex;align-items:center;gap:13px}.header-icon{position:relative;width:34px;height:34px;border:0;background:transparent;color:#61747e;display:grid;place-items:center;cursor:pointer;text-decoration:none}.header-icon svg{width:18px}.header-icon i{position:absolute;right:1px;top:0;min-width:15px;height:15px;padding:0 3px;border-radius:8px;background:var(--red);color:#fff;font-size:9px;font-style:normal;display:grid;place-items:center}.divider{height:24px;border-left:1px solid var(--line)}.user{display:flex;align-items:center;gap:9px}.user>span{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:#e8f1f1;color:var(--teal)}.user svg{width:17px}.user b,.user small{display:block}.user b{font-size:12px}.user small{font-size:9px;color:#839199;margin-top:3px}.system-strip{height:29px;padding:0 26px;background:#f7f9fa;border-bottom:1px solid #e2e8eb;display:flex;align-items:center;gap:9px;font-size:9px;color:#7b8c94}.system-strip span{display:flex;align-items:center;gap:5px}.system-strip svg{width:12px}.system-strip b{color:var(--green)}.system-strip time{margin-left:auto}.collapsed .sidebar{width:66px}.collapsed .logo{padding:0 15px}.collapsed .logo>div,.collapsed nav span,.collapsed .connection{display:none}.collapsed .sidebar nav a{justify-content:center;padding:0}.collapsed .content-shell{margin-left:66px}.scrim{display:none}@media(max-width:800px){.sidebar{transform:translateX(-100%);width:224px}.sidebar.open{transform:none}.content-shell,.collapsed .content-shell{margin-left:0}.menu{display:grid;place-items:center;width:34px;height:34px;border:0;background:transparent}.menu svg{width:20px}.mobile-close{display:block;margin-left:auto}.scrim{display:block;position:fixed;inset:0;background:#06111388;z-index:15}.user>div,.divider{display:none}.app-header{padding:0 13px}.system-strip{padding:0 15px}}
.user{text-decoration:none;color:inherit;padding:5px 7px;border-radius:4px}.user:hover{background:#f0f5f5}
</style>
