import { defineStore } from 'pinia'
import { deviceApi } from '@/api'

export const useDeviceStore = defineStore('device', {
  state: () => ({
    devices: [],
    loading: false,
  }),

  getters: {
    onlineCount: (state) =>
      state.devices.filter((d) => ['online', 'charging'].includes(d.status)).length,
    chargingCount: (state) =>
      state.devices.filter((d) => d.status === 'charging').length,
    faultCount: (state) =>
      state.devices.filter((d) => d.status === 'fault').length,
  },

  actions: {
    async fetchDevices() {
      this.loading = true
      try {
        const res = await deviceApi.list()
        if (res.code === 200) {
          this.devices = res.data
        }
      } finally {
        this.loading = false
      }
    },

    /** 实时更新指定设备状态（由 WebSocket status_change 事件驱动） */
    updateDeviceStatus(deviceId, newStatus) {
      const idx = this.devices.findIndex((d) => d.device_id === deviceId)
      if (idx !== -1 && this.devices[idx].status !== newStatus) {
        this.devices[idx] = { ...this.devices[idx], status: newStatus }
      }
    },
  },
})
