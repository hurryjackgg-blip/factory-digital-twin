import axios from '/node_modules/axios/dist/esm/axios.js'
import router from '../router'

export const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE || '', timeout: 8000 })
api.interceptors.request.use(config => {
  const token = localStorage.getItem('dt_session')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
api.interceptors.response.use(response => response, error => {
  const status = error?.response?.status
  if (status === 401) {
    localStorage.removeItem('dt_session')
    localStorage.removeItem('dt_role')
    localStorage.removeItem('dt_user')
    localStorage.removeItem('dt_username')
    if (router.currentRoute.value.path !== '/login') router.replace('/login')
  }
  return Promise.reject(error)
})

export function commandErrorMessage(error: any, fallback = '指令发送失败，请稍后重试') {
  const status = error?.response?.status
  if (status === 401) return '登录已过期，请重新登录后再执行指令'
  if (status === 403) return '当前账号没有执行该指令的权限，请切换维护工程师或管理员账号'
  if (status === 404) return '设备或生产线不存在，请刷新实时数据后重试'
  if (status === 502 || status === 503) return 'MQTT 实时链路未连接，请检查设备模拟器和 MQTT 服务'
  if (!error?.response) return '后端服务未连接，请确认 8080 端口服务正在运行'
  return fallback
}
