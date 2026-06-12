/**
 * 电池档案 API
 */
import { request } from './request'

/** 获取电池列表 */
export const getBatteries = () =>
  request({ url: '/batteries', method: 'GET' })

/** 获取电池详情 */
export const getBatteryDetail = (id) =>
  request({ url: `/batteries/${id}`, method: 'GET' })

/** 获取电池健康度报告 */
export const getBatteryHealth = (id) =>
  request({ url: `/batteries/${id}/health`, method: 'GET' })
