import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus/dist/index.full.mjs'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'
import './styles/base.css'
import './styles/element-theme.css'

createApp(App).use(createPinia()).use(router).use(ElementPlus).mount('#app')
