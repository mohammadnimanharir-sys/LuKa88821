import { defineStore } from 'pinia'
import { wsClient } from '../../utils/websocket'
import { useDeviceStore } from './device'

export const useWebsocketStore = defineStore('websocket', {
  state: () => ({
    connected: false,
    everConnected: false,
    reconnecting: false,
    reconnectCount: 0,
    lastError: null,
    // 最新的命令执行结果（页面可以监听此状态来弹出提示）
    lastCommandResult: null,
  }),
  actions: {
    connect(deviceId) {
      const deviceStore = useDeviceStore()
      wsClient.on('open', () => {
        this.connected = true
        this.everConnected = true
        this.reconnecting = false
      })
      wsClient.on('close', () => { this.connected = false })
      wsClient.on('error', (err) => { this.lastError = err })
      wsClient.on('message', (data) => {
        if (data.type === 'realtime_data') {
          deviceStore.updateRealtimeData(data)
        }
      })
      // 监听状态变更事件，实时更新设备列表状态
      wsClient.on('status_change', (data) => {
        if (data && data.device_id && data.status) {
          console.log('[WS] 收到状态变更:', data.device_id, '->', data.status)
          deviceStore.updateDeviceStatus(data.device_id, data.status)
        }
      })
      // 监听命令执行结果，保存最新结果供页面读取
      wsClient.on('command_result', (data) => {
        console.log('[WS] 收到命令执行结果:', data)
        // 使用展开对象+时间戳确保每次都是新引用，Vue watch 一定能触发
        this.lastCommandResult = { ...data, _receivedAt: Date.now() }
        // 同时触发 toast 提示
        if (data && data.command) {
          const labels = { cutoff: '切断充电', resume: '恢复充电', reset: '设备复位' }
          const label = labels[data.command] || data.command
          if (data.success) {
            uni.showToast({ title: `${label}已执行`, icon: 'success', duration: 2000 })
          } else {
            uni.showToast({ title: `${label}执行失败`, icon: 'error', duration: 2000 })
          }
        }
      })
      wsClient.on('maxReconnect', () => {
        this.reconnecting = false
        uni.showToast({ title: '实时连接已断开，请刷新页面', icon: 'none', duration: 3000 })
      })
      wsClient.connect(deviceId)
    },
    disconnect() {
      wsClient.close()
      this.connected = false
      this.everConnected = false
      this.reconnecting = false
    }
  }
})
