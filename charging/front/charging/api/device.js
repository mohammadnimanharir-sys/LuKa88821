/**
 * 设备相关 API
 */
import { request } from './request'

/** 获取设备列表 */
export const getDevices = () =>
  request({ url: '/devices', method: 'GET' })

/** 绑定设备 */
export const bindDevice = (deviceId) =>
  request({ url: '/devices/bind', method: 'POST', data: { device_id: deviceId } })

/** 解绑设备 */
export const unbindDevice = (id) =>
  request({ url: `/devices/${id}/unbind`, method: 'DELETE' })

/** 获取设备详情 */
export const getDeviceDetail = (id) =>
  request({ url: `/devices/${id}`, method: 'GET' })

/** 更新设备信息 */
export const updateDevice = (id, data = {}) =>
  request({ url: `/devices/${id}`, method: 'PUT', data })

/** 获取设备实时数据（首次加载快照） */
export const getDeviceRealtime = (id) =>
  request({ url: `/devices/${id}/realtime`, method: 'GET' })

/** 获取设备实时数据历史（用于图表初始化） */
export const getDeviceRealtimeHistory = (id, limit = 10) =>
  request({ url: `/devices/${id}/realtime/history?limit=${limit}`, method: 'GET' })
