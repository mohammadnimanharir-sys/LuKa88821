/**
 * 充电记录相关 API
 */
import { request } from './request'

/**
 * 获取充电记录列表（分页）
 * @param {object} params { page, page_size, device_id, start_date, end_date }
 */
export const getChargingRecords = (params = {}) =>
  request({ url: '/charging/records', method: 'GET', params })

/** 获取单次充电详情 */
export const getChargingDetail = (id) =>
  request({ url: `/charging/records/${id}`, method: 'GET' })

/**
 * 获取历史数据曲线
 * @param {object} params { record_id, type } type: voltage|current|temperature
 */
export const getHistoryData = (params = {}) =>
  request({ url: '/charging/history-data', method: 'GET', params })

/** 获取充电汇总（累计电量等） */
export const getChargingSummary = () =>
  request({ url: '/charging/summary', method: 'GET' })

/**
 * 导出充电记录 CSV
 * @param {object} params { device_id, start_date, end_date }
 */
export const exportRecords = (params = {}) =>
  request({ url: '/charging/export', method: 'GET', params })
