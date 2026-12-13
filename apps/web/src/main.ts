import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './styles/base.css'
import './styles/element-theme.css'
import './styles/operations.css'
import './styles/frost.css'
import './styles/theme-light.css'
import './styles/industrial-shell.css'
import { installUiMotion } from './effects/uiMotion'
import './composables/useTheme'

createApp(App).use(createPinia()).use(router).mount('#app')
installUiMotion()
