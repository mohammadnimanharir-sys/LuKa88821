/**
 * 预警相关 API
 */
import { request } from './request'

/**
 * 获取预警列表
 * @param {object} params { page, page_size, device_id, type, is_read }
 */
export const getAlerts = (params = {}) =>
  request({ url: '/alerts', method: 'GET', params })

/** 获取预警详情 */
export const getAlertDetail = (id) =>
  request({ url: `/alerts/${id}`, method: 'GET' })

/** 标记预警已读 */
export const markAlertRead = (id) =>
  request({ url: `/alerts/${id}/read`, method: 'PUT' })

/** 获取未读预警数量（静默请求，不弹 toast） */
export const getUnreadCount = () =>
  request({ url: '/alerts/unread-count', method: 'GET', silent: true })

/** 全部已读（调用后端批量接口，按当前用户user_id隔离） */
export const markAllAlertsRead = () =>
  request({ url: '/alerts/read-all', method: 'PUT' })
