import request from './request'

export const authApi = {
  /** 手机号 + 密码登录 */
  login: (data) => request.post('/auth/login', data),

  /** 刷新 access token */
  refresh: () => request.post('/auth/refresh', null, {
    headers: { Authorization: `Bearer ${localStorage.getItem('refresh_token')}` },
  }),

  /** 退出登录 */
  logout: () => request.post('/auth/logout'),

  /** 更新资料 */
  updateProfile: (data) => request.put('/auth/profile', data),
}
