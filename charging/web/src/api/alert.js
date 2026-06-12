import request from './request'

export const alertApi = {
  /** 获取告警列表（分页，可按类型/已读状态筛选） */
  list: (params) => request.get('/alerts', { params }),

  /** 未读告警数量 */
  unreadCount: () => request.get('/alerts/unread-count'),

  /** 获取告警详情 */
  get: (id) => request.get(`/alerts/${id}`),

  /** 标记单条已读 */
  markRead: (id) => request.put(`/alerts/${id}/read`),

  /** 全部标记已读 */
  markAllRead: () => request.put('/alerts/read-all'),
}
