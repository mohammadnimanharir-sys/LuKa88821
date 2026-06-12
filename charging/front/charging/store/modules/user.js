import { defineStore } from 'pinia'
import { storage } from '../../utils/storage'
import {
  loginWithPassword as apiLoginWithPassword,
  loginWithWechat as apiLoginWithWechat,
  registerWithPassword as apiRegisterWithPassword,
  logout as apiLogout,
  deleteAccount as apiDeleteAccount
} from '../../api/auth'
import { getUnreadCount as apiGetUnreadCount } from '../../api/alert'
import { saveAuthData, redirectToLogin } from '../../utils/auth'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: storage.getToken(),
    userInfo: storage.getUserInfo(),
    unreadAlertCount: 0
  }),
  getters: {
    isLoggedIn: state => !!state.token
  },
  actions: {
    async loginWithPassword(phone, password) {
      const data = await apiLoginWithPassword(phone, password)
      saveAuthData(data)
      this.token = data.access_token
      this.userInfo = data.user
      storage.setUserInfo(data.user)
      return data
    },
    async loginWithWechat(code, nickname, avatar) {
      const data = await apiLoginWithWechat(code, nickname, avatar)
      saveAuthData(data)
      this.token = data.access_token
      this.userInfo = data.user
      storage.setUserInfo(data.user)
      return data
    },
    async registerWithPassword(phone, nickname, password) {
      const data = await apiRegisterWithPassword(phone, nickname, password)
      saveAuthData(data)
      this.token = data.access_token
      this.userInfo = data.user
      storage.setUserInfo(data.user)
      return data
    },
    async logout() {
      try { await apiLogout() } catch (_) {}
      storage.removeToken()
      storage.removeUserInfo()
      this.token = ''
      this.userInfo = null
      this.unreadAlertCount = 0
      redirectToLogin()
    },
    async deleteAccount() {
      await apiDeleteAccount()
      storage.removeToken()
      storage.removeUserInfo()
      this.token = ''
      this.userInfo = null
      this.unreadAlertCount = 0
      redirectToLogin()
    },
    updateUnreadCount(count) {
      this.unreadAlertCount = count
    },
    async fetchUnreadAlertCount() {
      const res = await apiGetUnreadCount()
      const count = res?.count ?? 0
      this.unreadAlertCount = count
      return count
    }
  }
})
