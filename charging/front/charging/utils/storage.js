/**
 * 本地存储工具
 * 统一管理 Token、用户信息、设备缓存
 */

const KEYS = {
  TOKEN: 'access_token',
  REFRESH_TOKEN: 'refresh_token',
  USER_INFO: 'user_info',
  DEVICE_LIST: 'device_list',
  CURRENT_DEVICE: 'current_device'
}

export const storage = {
  // ---- Token ----
  setToken(token) {
    uni.setStorageSync(KEYS.TOKEN, token)
  },
  getToken() {
    return uni.getStorageSync(KEYS.TOKEN) || ''
  },
  setRefreshToken(token) {
    uni.setStorageSync(KEYS.REFRESH_TOKEN, token)
  },
  getRefreshToken() {
    return uni.getStorageSync(KEYS.REFRESH_TOKEN) || ''
  },
  removeToken() {
    uni.removeStorageSync(KEYS.TOKEN)
    uni.removeStorageSync(KEYS.REFRESH_TOKEN)
  },

  // ---- 用户信息 ----
  setUserInfo(info) {
    uni.setStorageSync(KEYS.USER_INFO, JSON.stringify(info))
  },
  getUserInfo() {
    const raw = uni.getStorageSync(KEYS.USER_INFO)
    return raw ? JSON.parse(raw) : null
  },
  removeUserInfo() {
    uni.removeStorageSync(KEYS.USER_INFO)
  },

  // ---- 设备缓存 ----
  setDeviceList(list) {
    uni.setStorageSync(KEYS.DEVICE_LIST, JSON.stringify(list))
  },
  getDeviceList() {
    const raw = uni.getStorageSync(KEYS.DEVICE_LIST)
    return raw ? JSON.parse(raw) : []
  },
  setCurrentDevice(device) {
    uni.setStorageSync(KEYS.CURRENT_DEVICE, JSON.stringify(device))
  },
  getCurrentDevice() {
    const raw = uni.getStorageSync(KEYS.CURRENT_DEVICE)
    return raw ? JSON.parse(raw) : null
  },

  // ---- 清除全部 ----
  clearAll() {
    uni.clearStorageSync()
  }
}
