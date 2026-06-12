/**
 * 实时通道：H5/App 端使用 socket.io-client 对接 Flask-SocketIO
 * 微信小程序端：socket.io-client 无法运行（无 XHR/fetch，wx.connectSocket 不兼容 Engine.IO 协议）
 * 小程序端直接跳过 WS，由各页面的 HTTP 轮询兜底
 */
import { io } from 'socket.io-client'
import { storage } from './storage'
import {
  SOCKET_IO_URL,
  WS_RECONNECT_DELAY,
  WS_MAX_RECONNECT,
  WS_HEARTBEAT_INTERVAL
} from './constants'

// #ifndef MP-WEIXIN
class WebSocketClient {
  constructor() {
    this.socket = null
    this.deviceId = null
    this.heartbeatTimer = null
    this.messageQueue = []
    this.isConnected = false
    this.listeners = {}
    this.manualClose = false
  }

  connect(deviceId) {
    this.deviceId = deviceId
    this.manualClose = false
    const token = storage.getToken()

    if (this.socket) {
      this.socket.removeAllListeners()
      this.socket.disconnect()
      this.socket = null
    }

    console.log('[WS] 连接中...')

    this.socket = io(SOCKET_IO_URL, {
      path: '/socket.io',
      query: { token: token || '', device_id: deviceId },
      transports: ['websocket', 'polling'],
      timeout: 20000,
      reconnection: true,
      reconnectionDelay: WS_RECONNECT_DELAY,
      reconnectionAttempts: WS_MAX_RECONNECT,
      autoConnect: true
    })

    this.socket.on('connect', () => {
      console.log('[WS] 已连接')
      this.isConnected = true
      this._startHeartbeat()
      this._flushQueue()
      this._emit('open')
    })

    this.socket.on('realtime_data', (payload) => {
      this._emit('message', payload)
    })

    this.socket.on('status_change', (payload) => {
      this._emit('status_change', payload)
    })

    // 命令执行结果（设备回复后由后端推送）
    this.socket.on('command_result', (payload) => {
      this._emit('command_result', payload)
    })

    this.socket.on('connected', () => {})

    this.socket.on('pong', () => {})

    this.socket.on('connect_error', (err) => {
      console.error('[WS] 连接错误', err?.message || err)
      this._emit('error', err)
    })

    this.socket.on('disconnect', (reason) => {
      console.log('[WS] 连接关闭', reason || '')
      this.isConnected = false
      this._stopHeartbeat()
      this._emit('close')
    })

    this.socket.io.on('reconnect_failed', () => {
      console.warn('[WS] 已达最大重连次数，停止重连')
      this._emit('maxReconnect')
    })
  }

  send(data) {
    const obj = typeof data === 'string' ? JSON.parse(data) : data
    if (this.socket?.connected && obj && typeof obj.type === 'string') {
      this.socket.emit(obj.type, obj)
      return
    }
    this.messageQueue.push(data)
  }

  close() {
    this.manualClose = true
    this._stopHeartbeat()
    if (this.socket) {
      this.socket.io.reconnection(false)
      this.socket.disconnect()
      this.socket = null
    }
    this.isConnected = false
  }

  on(event, callback) {
    this.listeners[event] = callback
  }

  _emit(event, data) {
    if (this.listeners[event]) {
      this.listeners[event](data)
    }
  }

  _startHeartbeat() {
    this._stopHeartbeat()
    this.heartbeatTimer = setInterval(() => {
      if (this.socket?.connected) {
        this.socket.emit('ping')
      }
    }, WS_HEARTBEAT_INTERVAL)
  }

  _stopHeartbeat() {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer)
      this.heartbeatTimer = null
    }
  }

  _flushQueue() {
    while (this.messageQueue.length > 0) {
      const msg = this.messageQueue.shift()
      this.send(msg)
    }
  }
}
// #endif

// #ifdef MP-WEIXIN
// 小程序端空实现：socket.io-client 无法在小程序环境运行
// 实时数据由各页面的 HTTP 轮询（已配置）兜底更新
class WebSocketClientMP {
  constructor() {
    this.isConnected = false
    this.listeners = {}
  }
  connect() {
    console.log('[WS] 小程序环境已禁用 WebSocket，使用 HTTP 轮询')
  }
  send() {}
  close() {}
  on(event, callback) {
    this.listeners[event] = callback
  }
}
// #endif

// #ifdef MP-WEIXIN
export const wsClient = new WebSocketClientMP()
// #endif

// #ifndef MP-WEIXIN
export const wsClient = new WebSocketClient()
// #endif
