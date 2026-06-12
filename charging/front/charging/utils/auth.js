/**
 * 认证工具
 * Token 有效性检查、登录跳转
 */
import { storage } from './storage'

/**
 * 检查是否已登录
 */
export function isLoggedIn() {
  return !!storage.getToken()
}

/**
 * 跳转到登录页（清除当前页面栈）
 */
export function redirectToLogin() {
  uni.reLaunch({ url: '/pages/auth/login' })
}

/**
 * 退出登录：清除本地数据并跳转登录页
 */
export function logout() {
  storage.removeToken()
  storage.removeUserInfo()
  redirectToLogin()
}

/**
 * 登录成功后保存凭证
 */
export function saveAuthData({ access_token, refresh_token, user }) {
  storage.setToken(access_token)
  if (refresh_token) storage.setRefreshToken(refresh_token)
  if (user) storage.setUserInfo(user)
}
