import axios from 'axios'
import { ElMessage } from 'element-plus'
import { getToken, clearAuth } from './auth'

// 统一响应约定：{ code, message, data }
// code === 0 表示成功；401 表示未登录/凭证失效
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 30000
})

// 请求拦截：附加 JWT
service.interceptors.request.use(
  (config) => {
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截：统一解包与错误提示
service.interceptors.response.use(
  (response) => {
    const res = response.data
    // 兼容直接返回二进制（文件下载）等非包裹响应
    if (res instanceof Blob) return res
    if (res && typeof res === 'object' && 'code' in res) {
      if (res.code === 0) return res.data
      if (res.code === 401) {
        handleUnauthorized()
      } else {
        ElMessage.error(res.message || '请求失败')
      }
      return Promise.reject(new Error(res.message || '请求失败'))
    }
    return res
  },
  (error) => {
    const status = error.response?.status
    if (status === 401) {
      handleUnauthorized()
    } else {
      ElMessage.error(error.response?.data?.message || error.message || '网络错误')
    }
    return Promise.reject(error)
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
