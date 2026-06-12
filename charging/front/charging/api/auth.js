/**
 * 认证相关 API
 */
import { request } from './request'

/** 密码登录 */
export const loginWithPassword = (phone, password) =>
  request({ url: '/auth/login', method: 'POST', data: { phone, password } })

/** 微信小程序登录 */
export const loginWithWechat = (code, nickname, avatar) =>
  request({ url: '/auth/wechat-login', method: 'POST', data: { code, nickname, avatar } })

/** 注册（密码） */
export const registerWithPassword = (phone, nickname, password) =>
  request({ url: '/auth/register', method: 'POST', data: { phone, nickname, password } })

/** 设置/修改密码（需登录） */
export const setPassword = (password) =>
  request({ url: '/auth/set-password', method: 'POST', data: { password } })

/** 注销账户（需登录） */
export const deleteAccount = () =>
  request({ url: '/auth/delete-account', method: 'DELETE' })

/** 刷新 Token（由 request.js 内部调用） */
export const refreshToken = () =>
  request({ url: '/auth/refresh', method: 'POST' })

/** 退出登录 */
export const logout = () =>
  request({ url: '/auth/logout', method: 'POST' })

/** 更新昵称/头像 */
export const updateProfile = (data) =>
  request({ url: '/auth/profile', method: 'PUT', data })
