/**
 * 远程控制 API
 */
import { request } from './request'

/** 切断充电 */
export const cutoffCharging = (deviceId) =>
  request({ url: '/control/cutoff', method: 'POST', data: { device_id: deviceId } })

/** 恢复充电 */
export const resumeCharging = (deviceId) =>
  request({ url: '/control/resume', method: 'POST', data: { device_id: deviceId } })

/** 设备复位 */
export const resetDevice = (deviceId) =>
  request({ url: '/control/reset', method: 'POST', data: { device_id: deviceId } })
