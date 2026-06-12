import request from './request'

export const controlApi = {
  /** 切断充电回路 */
  cutoff: (deviceId) => request.post('/control/cutoff', { device_id: deviceId }),

  /** 恢复充电回路 */
  resume: (deviceId) => request.post('/control/resume', { device_id: deviceId }),

  /** 设备复位 */
  reset: (deviceId) => request.post('/control/reset', { device_id: deviceId }),
}
