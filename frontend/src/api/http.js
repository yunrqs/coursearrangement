import axios from 'axios'

// 统一封装的 axios 实例，baseURL 走 vite 代理 /api
const http = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 统一响应拦截：后端约定返回 { code, data, message }
http.interceptors.response.use(
  (resp) => resp.data,
  (err) => Promise.reject(err)
)

export default http