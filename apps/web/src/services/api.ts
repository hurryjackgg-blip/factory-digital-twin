import axios from '/node_modules/axios/dist/esm/axios.js'

export const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE || '', timeout: 8000 })
api.interceptors.request.use(config => {
  const token = localStorage.getItem('dt_session')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
api.interceptors.response.use(response => response, error => Promise.reject(error))
