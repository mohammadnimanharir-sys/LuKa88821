/**
 * HTTP 请求封装
 * - 自动附加 Token
 * - 统一错误处理
 * - Token 过期自动刷新（401 时）
 * - Loading 状态管理
 */
import { BASE_URL } from '../utils/constants'
import { storage } from '../utils/storage'
import { redirectToLogin } from '../utils/auth'

let isRefreshing = false
let pendingRequests = []  // 等待 Token 刷新的请求队列

/**
 * 刷新 Token
 */
async function refreshToken() {
  const refreshTk = storage.getRefreshToken()
  if (!refreshTk) {
    redirectToLogin()
    return null
  }
  return new Promise((resolve) => {
    uni.request({
      url: `${BASE_URL}/auth/refresh`,
      method: 'POST',
      header: { Authorization: `Bearer ${refreshTk}` },
      success: (res) => {
        if (res.data && res.data.code === 200) {
          const { access_token } = res.data.data
          storage.setToken(access_token)
          resolve(access_token)
        } else {
          redirectToLogin()
          resolve(null)
        }
      },
      fail: () => {
        redirectToLogin()
        resolve(null)
      }
    })
  })
}

/**
 * 核心请求函数
 * @param {object} options { url, method, data, params, showLoading, silent }
 *   - silent: true 时 401/500 等错误不弹 toast（用于后台静默请求）
 */
export function request(options = {}) {
  const {
    url,
    method = 'GET',
    data = {},
    params = {},
    showLoading = false,
    silent = false,
    _retry = false
  } = options

  if (showLoading) {
    uni.showLoading({ title: '加载中...', mask: true })
  }

  // 拼接 query 参数
  let fullUrl = `${BASE_URL}${url}`
  const queryStr = Object.keys(params)
    .filter(k => params[k] !== undefined && params[k] !== null)
    .map(k => `${encodeURIComponent(k)}=${encodeURIComponent(params[k])}`)
    .join('&')
  if (queryStr) fullUrl += `?${queryStr}`

  const token = storage.getToken()
  const header = {
    'Content-Type': 'application/json'
  }
  if (token) header['Authorization'] = `Bearer ${token}`

  return new Promise((resolve, reject) => {
    uni.request({
      url: fullUrl,
      method,
      data,
      header,
      success: async (res) => {
        if (showLoading) uni.hideLoading()

        const { statusCode, data: resData } = res

        // Token 过期
        if (statusCode === 401 && !_retry) {
          if (isRefreshing) {
            // 加入等待队列
            pendingRequests.push({ options, resolve, reject })
            return
          }
          isRefreshing = true
          const newToken = await refreshToken()
          isRefreshing = false

          if (newToken) {
            // 重试原请求
            const retryResult = await request({ ...options, _retry: true })
            resolve(retryResult)
            // 重试队列中的请求
            pendingRequests.forEach(({ options: o, resolve: r, reject: rj }) => {
              request({ ...o, _retry: true }).then(r).catch(rj)
            })
            pendingRequests = []
          } else {
            reject(new Error('登录已过期，请重新登录'))
          }
          return
        }

        if (statusCode === 403) {
          if (!silent) uni.showToast({ title: '无权限访问', icon: 'none' })
          reject(new Error('无权限访问'))
          return
        }

        if (statusCode >= 500) {
          const msg = resData?.message || '服务器错误，请稍后重试'
          if (!silent) uni.showToast({ title: msg, icon: 'none' })
          reject(new Error(msg))
          return
        }

        if (resData && resData.code === 200) {
          resolve(resData.data)
        } else {
          const msg = resData?.message || '请求失败'
          if (!silent) uni.showToast({ title: msg, icon: 'none' })
          reject(new Error(msg))
        }
      },
      fail: (err) => {
        if (showLoading) uni.hideLoading()
        if (!silent) uni.showToast({ title: '网络连接失败', icon: 'none' })
        reject(err)
      }
    })
  })
}
