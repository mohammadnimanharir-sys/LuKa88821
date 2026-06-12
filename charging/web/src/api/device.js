import request from './request'

export const deviceApi = {
  /** 获取当前用户所有设备 */
  list: () => request.get('/devices'),

  /** 获取单台设备详情 */
  get: (id) => request.get(`/devices/${id}`),

  /** 获取设备最新实时数据（Redis 快照） */
  getRealtime: (id) => request.get(`/devices/${id}/realtime`),

  /** 更新设备名/位置 */
  update: (id, data) => request.put(`/devices/${id}`, data),

  /** 绑定设备 */
  bind: (deviceId) => request.post('/devices/bind', { device_id: deviceId }),

  /** 解绑设备 */
  unbind: (id) => request.delete(`/devices/${id}/unbind`),

  /** 获取实时数据历史（用于图表初始化） */
  getRealtimeHistory: (id, limit = 10) => request.get(`/devices/${id}/realtime/history`, { params: { limit } }),
}
