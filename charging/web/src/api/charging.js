import request from './request'

export const chargingApi = {
  /** 充电记录列表（分页+筛选） */
  records: (params) => request.get('/charging/records', { params }),

  /** 单条充电记录详情 */
  getRecord: (id) => request.get(`/charging/records/${id}`),

  /** 总充电量统计 */
  summary: () => request.get('/charging/summary'),

  /** 导出 CSV（返回 Blob） */
  exportCsv: (params) =>
    request.get('/charging/records/export', {
      params,
      responseType: 'blob',
    }),
}
