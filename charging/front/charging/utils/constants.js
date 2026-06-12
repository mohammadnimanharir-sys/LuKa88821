/**
 * 全局常量
 */

// API 基础地址
const API_ORIGIN = (() => {
  try {
    if (typeof uni !== 'undefined' && typeof uni.getStorageSync === 'function') {
      const v = uni.getStorageSync('API_ORIGIN')
      if (typeof v === 'string' && v.trim()) return v.trim().replace(/\/+$/, '')
    }
  } catch {}

  if (typeof window !== 'undefined' && window.location?.hostname) {
    return `${window.location.protocol}//${window.location.hostname}:5000`
  }
  return 'http://127.0.0.1:5000'
})()

export const BASE_URL = `${API_ORIGIN}/api/v1`

/** Socket.IO 服务根地址（与 API 同源，Flask-SocketIO 默认 path=/socket.io） */
export const SOCKET_IO_URL = (() => {
  try {
    return new URL(BASE_URL).origin
  } catch {
    return 'http://localhost:5000'
  }
})()

// 设备状态
export const DEVICE_STATUS = {
  ONLINE: 'online',
  OFFLINE: 'offline',
  CHARGING: 'charging',
  FAULT: 'fault'
}

export const DEVICE_STATUS_LABEL = {
  online: '在线',
  offline: '离线',
  charging: '充电中',
  fault: '故障'
}

export const DEVICE_STATUS_COLOR = {
  online: '#52c41a',
  offline: '#999999',
  charging: '#1890ff',
  fault: '#ff4d4f'
}

// 充电状态
export const CHARGING_STATUS = {
  CHARGING: 'charging',
  STOPPED: 'stopped',
  FAULT: 'fault'
}

export const CHARGING_STATUS_LABEL = {
  charging: '充电中',
  stopped: '已停止',
  fault: '异常'
}

// 预警类型
export const ALERT_TYPE = {
  OVERVOLTAGE: 'overvoltage',
  UNDERVOLTAGE: 'undervoltage',
  OVERCURRENT: 'overcurrent',
  TEMPERATURE: 'temperature',
  RESISTANCE: 'resistance',
  RIPPLE: 'ripple',
  TEMP_RISE: 'temp_rise'
}

export const ALERT_TYPE_LABEL = {
  overvoltage: '过压预警',
  undervoltage: '欠压预警',
  overcurrent: '过流预警',
  temperature: '温度异常',
  resistance: '内阻异常',
  ripple: '纹波异常',
  temp_rise: '温升异常'
}

// 预警等级
export const ALERT_LEVEL = {
  HIGH: 'high',
  MEDIUM: 'medium',
  LOW: 'low'
}

export const ALERT_LEVEL_COLOR = {
  high: '#ff4d4f',
  medium: '#faad14',
  low: '#1890ff'
}

// 分页默认值
export const PAGE_SIZE = 20

// WebSocket 重连配置
export const WS_RECONNECT_DELAY = 3000   // 3 秒
export const WS_MAX_RECONNECT = 5        // 最多重连 5 次
export const WS_HEARTBEAT_INTERVAL = 30000 // 30 秒心跳

// 图表最大数据点数（10 分钟 × 每 3 秒 = 200 点）
export const CHART_MAX_POINTS = 200
