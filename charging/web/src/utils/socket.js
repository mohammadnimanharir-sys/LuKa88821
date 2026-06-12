import { io } from 'socket.io-client'

let socket = null
let statusSocket = null

/**
 * 建立 WebSocket 连接，监听指定设备实时数据
 * @param {string} deviceId - 设备 device_id
 * @param {function} onData - 收到 realtime_data 时的回调
 * @param {function} [onStatusChange] - 收到 status_change 时的回调（可选）
 * @param {function} [onCommandResult] - 收到 command_result 时的回调（可选）
 * @param {function} [onConnectChange] - 连接状态变化回调 (connected: boolean) （可选）
 * @returns {function} disconnect - 断开函数
 */
export function connectDeviceSocket(deviceId, onData, onStatusChange, onCommandResult, onConnectChange) {
  const token = localStorage.getItem('access_token')
  console.log('[WS] connecting, token present:', !!token, 'token prefix:', (token || '').slice(0, 20))

  socket = io('/', {
    path: '/socket.io',
    query: { token, device_id: deviceId },
    transports: ['websocket'],
  })

  socket.on('connect', () => {
    console.log('[WS] 已连接 device:', deviceId)
    if (onConnectChange) onConnectChange(true)
  })

  socket.on('connected', (data) => {
    console.log('[WS] server confirmed connection:', data)
  })

  socket.on('realtime_data', (data) => {
    onData(data)
  })

  socket.on('status_change', (data) => {
    console.log('[WS] 收到状态变更:', data)
    if (onStatusChange) onStatusChange(data)
  })

  // 监听命令执行结果（设备回复后由后端推送）
  socket.on('command_result', (data) => {
    console.log('[WS] 收到命令执行结果:', data)
    if (onCommandResult) onCommandResult(data)
  })

  socket.on('disconnect', () => {
    console.warn('[WS] 连接断开')
    if (onConnectChange) onConnectChange(false)
  })

  socket.on('connect_error', (err) => {
    console.warn('[WS] 连接失败:', err.message)
    if (onConnectChange) onConnectChange(false)
  })

  return () => {
    if (socket) {
      socket.disconnect()
      socket = null
    }
  }
}

/**
 * 全局状态监听（供设备列表页 / Dashboard 使用）
 * 连接后接收所有设备的状态变更事件，并回调 onStatusChange(device_id, status)
 * @param {function} onStatusChange - (device_id, status) => void
 * @returns {function} disconnect
 */
export function connectStatusSocket(onStatusChange) {
  const token = localStorage.getItem('access_token')

  statusSocket = io('/', {
    path: '/socket.io',
    query: { token, device_id: '__global__' },
    transports: ['websocket'],
  })

  statusSocket.on('connect', () => {
    console.log('[WS] 全局状态监听已连接')
  })

  statusSocket.on('status_change', (data) => {
    if (data?.device_id && data?.status && onStatusChange) {
      onStatusChange(data.device_id, data.status)
    }
  })

  statusSocket.on('disconnect', () => {
    console.log('[WS] 全局状态监听断开')
  })

  statusSocket.on('connect_error', (err) => {
    console.warn('[WS] 全局状态监听连接失败', err.message)
  })

  return () => {
    if (statusSocket) {
      statusSocket.disconnect()
      statusSocket = null
    }
  }
}

