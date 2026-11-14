import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus/dist/index.full.mjs'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'
import './styles/base.css'
import './styles/statuses.css'

// 开发预览：地址带 ?demo=1 时写入演示会话并启用本地模拟遥测，无后端也能检查页面。
if (import.meta.env.DEV && new URLSearchParams(location.search).has('demo')) {
  localStorage.setItem('dt_session', 'demo-preview')
  localStorage.setItem('dt_user', '演示用户')
  localStorage.setItem('dt_role', 'ADMIN')
  localStorage.setItem('dt_mock', '1')
}

createApp(App).use(createPinia()).use(router).use(ElementPlus).mount('#app')
