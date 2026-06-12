import { defineStore } from 'pinia'
import { storage } from '../../utils/storage'
import { getDevices, bindDevice as apiBind, unbindDevice as apiUnbind, getDeviceDetail, getDeviceRealtime, updateDevice as apiUpdate, getDeviceRealtimeHistory } from '../../api/device'

const CHART_MAX = 10

export const useDeviceStore = defineStore('device', {
  state: () => ({
    deviceList: storage.getDeviceList(),
    currentDevice: storage.getCurrentDevice(),
    realtimeData: null,
    chartHistory: { timestamps: [], voltage: [], current: [], temperature: [] },
    // 切断充电模式：切断后 voltage/current/power 冻结为 0，仅温度继续更新
    cutoffMode: false,
    cutoffReason: ''   // 切断原因文字（用于界面展示）
  }),
  actions: {
    async fetchDeviceList() {
      const list = await getDevices()
      this.deviceList = list
      storage.setDeviceList(list)
      return list
    },
    async refreshDeviceStatus() {
      const latestList = await getDevices()
      if (!Array.isArray(latestList)) return this.deviceList
      if (!Array.isArray(this.deviceList) || this.deviceList.length === 0) {
        this.deviceList = latestList
        storage.setDeviceList(latestList)
        return latestList
      }

      const map = new Map(latestList.map(d => [d.device_id, d]))
      const seen = new Set()
      const next = this.deviceList
        .map(d => {
          const latest = map.get(d.device_id)
          if (!latest) return null
          seen.add(d.device_id)
          return { ...d, status: latest.status, last_online: latest.last_on_line }
        })
        .filter(Boolean)

      latestList.forEach(d => {
        if (!seen.has(d.device_id)) next.push(d)
      })

      this.deviceList = next
      storage.setDeviceList(next)
      return next
    },
    async bindDevice(deviceId) {
      await apiBind(deviceId)
      await this.fetchDeviceList()
    },
    async unbindDevice(id) {
      await apiUnbind(id)
      await this.fetchDeviceList()
    },
    async fetchDeviceDetail(id) {
      const device = await getDeviceDetail(id)
      this.currentDevice = device
      storage.setCurrentDevice(device)
      return device
    },
    async updateDevice(id, payload = {}) {
      const device = await apiUpdate(id, payload)
      await this.fetchDeviceList()
      if (this.currentDevice?.id === id) {
        this.currentDevice = device
        storage.setCurrentDevice(device)
      }
      return device
    },
    async fetchRealtimeSnapshot(id) {
      const data = await getDeviceRealtime(id)
      this.updateRealtimeData(data)
      return data
    },
    updateRealtimeData(data) {
      if (!data || typeof data !== 'object') return
      // 检查是否是重复数据（根据时间戳）
      if (this.realtimeData?.timestamp === data.timestamp) {
        const prevStatus = this.realtimeData?.data?.status
        const nextStatus = data?.data?.status
        if (prevStatus === nextStatus) return
        this.realtimeData = data
        return
      }

      // 设备端自动切断检测：cutoff_reason 不为 normal/manual/空 时自动进入 cutoffMode
      const reason = data?.data?.cutoff_reason
      if (reason && reason !== 'normal' && reason !== 'manual' && reason !== '') {
        if (!this.cutoffMode) {
          this.cutoffMode = true
          const reasonLabels = { overvoltage: '电压过高', overcurrent: '电流过高', temperature: '温度过高', temp_rise: '温升速率过快' }
          this.cutoffReason = reasonLabels[reason] || reason
          const triggerVal = data?.data?.cutoff_trigger_value
          console.log(`[deviceStore] 设备自动切断，原因: ${this.cutoffReason}，触发值: ${triggerVal}，进入 cutoffMode`)
        }
      }

      // 切断模式下：冻结电压/电流/功率为 0，仅温度继续更新，同时更新图表
      if (this.cutoffMode) {
        const dd = data.data
        const incomingStatus = dd ? dd.status : void 0
        // 【多重退出条件】只要满足其一就退出 cutoffMode 恢复正常显示：
        // 1. status 明确为 charging（Web端恢复/设备自主恢复）
        // 2. 电压>0 且电流>0（说明继电器已导通，设备确实在充电）
        const hasActivePower = Number(dd?.voltage) > 1 && Number(dd?.current) > 0.1
        if (incomingStatus === 'charging' || hasActivePower) {
          this.cutoffMode = false
          this.cutoffReason = ''
          console.log(`[deviceStore] 退出 cutoffMode: status=${incomingStatus}, v=${dd?.voltage}, i=${dd?.current}`)
          // 递归调用，让该帧走正常充电分支（会加入图表）
          this.updateRealtimeData(data)
          return
        }
        const frozen = {
          ...data,
          data: {
            ...data.data,
            voltage: 0,
            current: 0,
            power: 0
          }
        }
        this.realtimeData = frozen
        // 切断后仍要继续更新温度折线（不限充电状态）
        // 设备 timestamp 不可靠，统一使用当前本地时间
        const ts = new Date()
        const label = `${ts.getHours().toString().padStart(2,'0')}:${ts.getMinutes().toString().padStart(2,'0')}:${ts.getSeconds().toString().padStart(2,'0')}`
        const h = this.chartHistory
        // 整体替换 chartHistory 对象引用，确保 Pinia 响应式触发 qiun-data-charts 重绘
        let newTimestamps  = [...h.timestamps, label]
        let newVoltage    = [...h.voltage, 0]
        let newCurrent    = [...h.current, 0]
        let newTemperature = [...h.temperature, data.data?.battery_temp_ear ?? data.data?.temperature ?? null]
        if (newTimestamps.length > CHART_MAX) {
          newTimestamps  = newTimestamps.slice(1)
          newVoltage     = newVoltage.slice(1)
          newCurrent     = newCurrent.slice(1)
          newTemperature = newTemperature.slice(1)
        }
        this.chartHistory = { timestamps: newTimestamps, voltage: newVoltage, current: newCurrent, temperature: newTemperature }
        return
      }

      const prevStatus = this.realtimeData?.data?.status
      this.realtimeData = data
      const status = data.data?.status
      if (status && data.device_id) {
        this.updateDeviceStatus(data.device_id, status)
      }

      // 检测到设备状态从 charging 变为 online/fault（即被外部/Web端切断），自动进入 cutoffMode
      // 这样 Web 端手动切断时，小程序也能感知到并继续更新图表（温度曲线）
      if (!this.cutoffMode && prevStatus === 'charging' && (status === 'online' || status === 'fault')) {
        if (this.chartHistory.timestamps.length > 0) {
          this.cutoffMode = true
          this.cutoffReason = ''
          console.log(`[deviceStore] 检测到外部切断 (${prevStatus}->${status})，自动进入 cutoffMode 继续更新温度图表`)
        }
      }

      if (status !== 'charging') return
      // 设备 timestamp 不可靠，统一使用当前本地时间
      const ts2 = new Date()
      const label2 = `${ts2.getHours().toString().padStart(2,'0')}:${ts2.getMinutes().toString().padStart(2,'0')}:${ts2.getSeconds().toString().padStart(2,'0')}`
      const h = this.chartHistory
      // 整体替换 chartHistory 对象引用，确保 Pinia 响应式触发 qiun-data-charts 重绘
      let newTimestamps2  = [...h.timestamps, label2]
      let newVoltage2     = [...h.voltage, data.data?.voltage ?? null]
      let newCurrent2     = [...h.current, data.data?.current ?? null]
      let newTemperature2 = [...h.temperature, data.data?.battery_temp_ear ?? data.data?.temperature ?? null]
      if (newTimestamps2.length > CHART_MAX) {
        newTimestamps2  = newTimestamps2.slice(1)
        newVoltage2     = newVoltage2.slice(1)
        newCurrent2     = newCurrent2.slice(1)
        newTemperature2 = newTemperature2.slice(1)
      }
      this.chartHistory = { timestamps: newTimestamps2, voltage: newVoltage2, current: newCurrent2, temperature: newTemperature2 }
    },
    clearChartHistory() {
      this.chartHistory = { timestamps: [], voltage: [], current: [], temperature: [] }
    },
    async initChartHistory(deviceDbId, limit = 10) {
      try {
        console.log('[deviceStore] initChartHistory start, deviceDbId:', deviceDbId, 'limit:', limit)
        const res = await getDeviceRealtimeHistory(deviceDbId, limit)
        console.log('[deviceStore] initChartHistory response:', JSON.stringify(res))
        // request 拦截器已解包 {code,data}，res 直接是数据对象，检查数据字段即可
        if (res && (res.timestamps || res.voltage || res.current)) {
          const d = res
          console.log('[deviceStore] initChartHistory data:', JSON.stringify(d))
          this.chartHistory = {
            timestamps: d.timestamps || [],
            voltage: d.voltage || [],
            current: d.current || [],
            temperature: d.temperature || []
          }
          console.log('[deviceStore] chartHistory updated, length:', this.chartHistory.timestamps.length)
        } else {
          console.warn('[deviceStore] initChartHistory: no data or error', res)
        }
      } catch (e) {
        console.error('[deviceStore] initChartHistory failed:', e)
      }
    },
    setCurrentDevice(device) {
      this.currentDevice = device
      storage.setCurrentDevice(device)
    },
    updateDeviceStatus(deviceId, status) {
      const device = this.deviceList.find(d => d.device_id === deviceId)
      if (device) device.status = status
      if (this.currentDevice?.device_id === deviceId) this.currentDevice.status = status
    },
    /** 进入切断模式：冻结电压/电流/功率，仅温度继续更新 */
    enterCutoffMode() {
      this.cutoffMode = true
    },
    /** 清除切断模式：恢复正常数据更新 */
    clearCutoffMode() {
      this.cutoffMode = false
      this.cutoffReason = ''
    }
  }
})
