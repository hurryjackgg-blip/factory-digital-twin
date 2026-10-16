import { createRouter, createWebHistory } from 'vue-router'
import AppShell from '../layouts/AppShell.vue'
import LoginView from '../views/LoginView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: LoginView, meta: { public: true } },
    { path: '/', component: AppShell, redirect: '/overview', children: [
      { path: 'overview', component: () => import('../views/OverviewView.vue'), meta: { title: '生产总览' } },
      { path: 'lines', component: () => import('../views/LinesView.vue'), meta: { title: '生产线控制台' } },
      { path: 'devices', component: () => import('../views/DevicesView.vue'), meta: { title: '设备实时数据' } },
      { path: 'twin', component: () => import('../views/TwinView.vue'), meta: { title: '三维数字孪生' } },
      { path: 'alarms', component: () => import('../views/AlarmsView.vue'), meta: { title: '告警中心' } },
      { path: 'safety', component: () => import('../views/SafetyView.vue'), meta: { title: '安全联锁' } },
      { path: 'analytics', component: () => import('../views/AnalyticsView.vue'), meta: { title: '统计分析' } },
      { path: 'profile', component: () => import('../views/ProfileView.vue'), meta: { title: '个人中心' } },
    ] },
    { path: '/:pathMatch(.*)*', redirect: '/overview' },
  ],
})

router.beforeEach(to => {
  if (!to.meta.public && !localStorage.getItem('dt_session')) return '/login'
  if (to.path === '/login' && localStorage.getItem('dt_session')) return '/overview'
})
router.afterEach(to => { document.title = `${String(to.meta.title || '登录')} - 恒智数字工厂` })
export default router
