import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 15000,
})

// 请求拦截：自动挂 JWT
request.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截：统一错误提示 + 401 自动跳登录
request.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const status = err.response?.status
    const msg = err.response?.data?.message || ''

    if (status === 401) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      window.location.href = '/login'
      return Promise.reject(err)
    }

    // 控制指令相关的请求，即使 HTTP 失败也不弹错误提示
    // 因为后端可能已经在乐观更新中成功下发了华为云指令
    const isControlRequest = err.config?.url?.includes('/control/')
    if (isControlRequest) {
      console.warn('[request] 控制指令请求异常（后端可能已成功下发）:', status, msg)
      return Promise.reject(err)
    }

    if (status === 403) {
      ElMessage.error('无权限访问')
    } else if (status >= 500) {
      ElMessage.error('服务器错误，请联系管理员')
    } else if (msg) {
      ElMessage.error(msg)
    }

    return Promise.reject(err)
  }
)

export default request
