import { defineStore } from 'pinia'
import { authApi } from '@/api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    accessToken: localStorage.getItem('access_token') || '',
  }),

  getters: {
    isLoggedIn: (state) => !!state.accessToken && !!state.user,
    isProperty: (state) => state.user?.role === 'property',
    nickname: (state) => state.user?.nickname || '管理员',
  },

  actions: {
    async login(phone, password) {
      const res = await authApi.login({ phone, password })
      if (res.code === 200) {
        const { access_token, refresh_token, user } = res.data
        this.accessToken = access_token
        this.user = user
        localStorage.setItem('access_token', access_token)
        localStorage.setItem('refresh_token', refresh_token)
        localStorage.setItem('user', JSON.stringify(user))
        return user
      }
      throw new Error(res.message || '登录失败')
    },

    async logout() {
      try {
        await authApi.logout()
      } catch {}
      this.accessToken = ''
      this.user = null
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('user')
    },

    updateUser(user) {
      this.user = { ...this.user, ...user }
      localStorage.setItem('user', JSON.stringify(this.user))
    },
  },
})
