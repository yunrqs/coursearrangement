import axios from 'axios'
import { ElMessage } from 'element-plus'
import { getToken, clearAuth } from './auth'

// 后端直接返回业务数据（对象/数组），错误返回 { detail } + HTTP 状态码。
// 这里统一做：请求体驼峰→下划线、响应下划线→驼峰、错误提示与 401 跳转。
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 30000
})

const KEY_ALIAS = { day_of_week: 'weekday' }

function toCamelKey(k) {
  if (KEY_ALIAS[k]) return KEY_ALIAS[k]
  return k.replace(/_([a-z0-9])/g, (_, c) => c.toUpperCase())
}

function toCamel(o) {
  if (Array.isArray(o)) return o.map(toCamel)
  if (o && typeof o === 'object' && !(o instanceof Blob)) {
    const r = {}
    for (const k of Object.keys(o)) r[toCamelKey(k)] = toCamel(o[k])
    return r
  }
  return o
}

// 个别字段的后端命名不是标准下划线形式，需要特殊映射
const SNAKE_ALIAS = { timeSlotId: 'timeslot_id', timeSlotIds: 'timeslot_ids' }

function toSnakeKey(k) {
  if (SNAKE_ALIAS[k]) return SNAKE_ALIAS[k]
  return k.replace(/([A-Z])/g, '_$1').toLowerCase()
}

function toSnake(o) {
  if (Array.isArray(o)) return o.map(toSnake)
  if (o && typeof o === 'object' && o.constructor === Object) {
    const r = {}
    for (const k of Object.keys(o)) r[toSnakeKey(k)] = toSnake(o[k])
    return r
  }
  return o
}

function detailMessage(detail) {
  if (Array.isArray(detail)) {
    return detail.map((d) => d.message || JSON.stringify(d)).join('；')
  }
  return detail
}

service.interceptors.request.use(
  (config) => {
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    if (
      config.data &&
      typeof config.data === 'object' &&
      !(config.data instanceof FormData) &&
      !(config.data instanceof Blob)
    ) {
      config.data = toSnake(config.data)
    }
    return config
  },
  (error) => Promise.reject(error)
)

service.interceptors.response.use(
  (response) => {
    const res = response.data
    if (res instanceof Blob) return res
    return toCamel(res)
  },
  (error) => {
    const status = error.response?.status
    const msg = detailMessage(error.response?.data?.detail) || error.message || '网络错误'
    if (status === 401 && window.location.pathname !== '/login') {
      handleUnauthorized()
    } else {
      ElMessage.error(msg)
    }
    return Promise.reject(new Error(msg))
  }
)

function handleUnauthorized() {
  clearAuth()
  if (window.location.pathname !== '/login') {
    ElMessage.error('登录已失效，请重新登录')
    window.location.href = '/login'
  }
}

export default service
