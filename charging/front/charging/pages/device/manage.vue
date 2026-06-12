<template>
  <view class="container">
    <uv-navbar
      title="设备管理"
      :fixed="true"
      :placeholder="true"
      bg-color="#F2F2F7"
      title-style="font-weight: bold; color: #1C1C1E; font-size: 34rpx;"
      auto-back
    />

    <view v-if="loading" class="loading-state">
      <uv-loading-icon color="#007AFF" :size="48" />
      <text class="loading-text">加载中...</text>
    </view>

    <view v-else-if="deviceList.length === 0" class="empty-state">
      <uv-icon name="empty-wifi-off" color="#C7C7CC" :size="80" />
      <text class="empty-text">暂无绑定设备</text>
      <uv-button
        text="去绑定设备"
        color="linear-gradient(135deg, #007AFF, #0056b3)"
        custom-style="margin-top: 40rpx; width: 280rpx; height: 88rpx; border-radius: 24rpx;"
        @click="goBindDevice"
      />
    </view>

    <scroll-view v-else scroll-y class="scroll-content">
      <view class="device-list">
        <view
          v-for="device in deviceList"
          :key="device.id"
          class="device-card"
        >
          <!-- 设备头部 -->
          <view class="card-header">
            <view class="device-icon-box" :class="device.status">
              <uv-icon
                :name="statusIconName(device.status)"
                :color="statusColor(device.status)"
                :size="32"
              />
            </view>
            <view class="device-title">
              <text class="device-name">{{ device.device_name || '未命名设备' }}</text>
              <view class="status-tag" :style="{ backgroundColor: statusColor(device.status) + '18', color: statusColor(device.status) }">
                {{ statusLabel(device.status) }}
              </view>
            </view>
          </view>

          <!-- 设备信息 -->
          <view class="info-rows">
            <view class="info-row">
              <text class="info-label">设备编号</text>
              <text class="info-value mono">{{ device.device_id }}</text>
            </view>
            <view class="info-row">
              <text class="info-label">设备型号</text>
              <text class="info-value">{{ device.device_type || 'WS63' }}</text>
            </view>
            <view class="info-row">
              <text class="info-label">使用地点</text>
              <text class="info-value" :class="{ placeholder: !device.location }">
                {{ device.location || '未设置' }}
              </text>
            </view>
          </view>

          <!-- 操作按钮 -->
          <view class="action-row">
            <view class="action-btn edit-btn" @click="openEdit(device)">
              <uv-icon name="edit-pen" color="#007AFF" :size="18" />
              <text>编辑信息</text>
            </view>
            <view class="action-btn unbind-btn" @click="confirmUnbind(device)">
              <uv-icon name="close-circle" color="#FF3B30" :size="18" />
              <text>解绑设备</text>
            </view>
          </view>
        </view>
      </view>

      <view class="add-wrap">
        <view class="add-device-btn" @click="goBindDevice">
          <uv-icon name="plus" color="#007AFF" :size="22" />
          <text>添加新设备</text>
        </view>
      </view>

      <view class="bottom-spacer" />
    </scroll-view>

    <!-- 编辑弹窗 -->
    <uv-popup ref="editPopup" mode="bottom" border-radius="32" :safe-area-inset-bottom="true">
      <view class="popup-content">
        <view class="popup-header">
          <text class="popup-title">编辑设备信息</text>
          <view class="popup-close" @click="closeEdit">
            <uv-icon name="close" color="#8E8E93" :size="22" />
          </view>
        </view>

        <view class="form-group">
          <text class="form-label">设备名称</text>
          <uv-input
            v-model="editForm.device_name"
            placeholder="请输入设备名称"
            border="surround"
            :custom-style="inputStyle"
            clearable
          />
        </view>

        <view class="form-group">
          <text class="form-label">使用地点</text>
          <uv-input
            v-model="editForm.location"
            placeholder="如：小区B栋1单元门口"
            border="surround"
            :custom-style="inputStyle"
            clearable
          />
        </view>

        <view class="form-group">
          <text class="form-label">设备型号</text>
          <view class="type-grid">
            <view
              v-for="t in deviceTypes"
              :key="t"
              class="type-chip"
              :class="{ active: editForm.device_type === t }"
              @click="editForm.device_type = t"
            >
              <text>{{ t }}</text>
            </view>
          </view>
        </view>

        <uv-button
          text="保存修改"
          :loading="saving"
          color="linear-gradient(135deg, #007AFF, #0056b3)"
          custom-style="height: 100rpx; border-radius: 24rpx; font-size: 32rpx; font-weight: 700; margin-top: 16rpx;"
          @click="saveEdit"
        />
      </view>
    </uv-popup>

    <!-- 解绑确认弹窗 -->
    <uv-modal
      ref="unbindModal"
      title="解绑设备"
      :content="`确定要解绑「${unbindTarget?.device_name || '该设备'}」吗？解绑后数据将保留，可重新绑定。`"
      confirm-text="确认解绑"
      cancel-text="取消"
      confirm-color="#FF3B30"
      :async-close="true"
      @confirm="doUnbind"
      @cancel="unbindTarget = null"
    />
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onShow, onHide, onPullDownRefresh } from '@dcloudio/uni-app'
import { useDeviceStore, useWebsocketStore } from '@/store'
import { DEVICE_STATUS_LABEL, DEVICE_STATUS_COLOR } from '@/utils/constants'

const deviceStore = useDeviceStore()
const wsStore = useWebsocketStore()
const deviceList = computed(() => deviceStore.deviceList)

const loading = ref(false)
const saving = ref(false)
const editPopup = ref(null)
const unbindModal = ref(null)
const unbindTarget = ref(null)

const deviceTypes = ['WS63', 'WS63E', 'WS63Pro', 'WS63Mini', 'WS63Plus']

const editForm = ref({ id: null, device_name: '', location: '', device_type: 'WS63' })

const inputStyle = { fontSize: '30rpx', height: '88rpx', borderRadius: '16rpx' }

const statusColor = (s) => DEVICE_STATUS_COLOR[s] || '#8E8E93'
const statusLabel = (s) => DEVICE_STATUS_LABEL[s] || '未知'
const statusIconName = (s) => {
  if (s === 'charging') return 'reload'
  if (s === 'online') return 'checkmark-circle-fill'
  if (s === 'fault') return 'warning-fill'
  return 'close-circle-fill'
}

const loadDevices = async (force = false) => {
  if (force || deviceList.value.length === 0) {
    loading.value = true
    try {
      await deviceStore.fetchDeviceList()
    } finally {
      loading.value = false
    }
  }
  // 连接全局状态监听，实时接收设备状态变更
  if (!wsStore.connected) {
    wsStore.connect('__global__')
  }
}

onShow(() => loadDevices().catch(() => {}))

onHide(() => {
  // 离开页面时断开全局连接，节省资源
  wsStore.disconnect()
})

onPullDownRefresh(async () => {
  await loadDevices(true).catch(() => {})
  uni.stopPullDownRefresh()
})

const openEdit = (device) => {
  editForm.value = {
    id: device.id,
    device_name: device.device_name || '',
    location: device.location || '',
    device_type: device.device_type || 'WS63'
  }
  editPopup.value?.open()
}

const closeEdit = () => editPopup.value?.close()

const saveEdit = async () => {
  if (saving.value) return
  saving.value = true
  try {
    await deviceStore.updateDevice(editForm.value.id, {
      device_name: editForm.value.device_name.trim(),
      location: editForm.value.location.trim(),
      device_type: editForm.value.device_type
    })
    uni.showToast({ title: '保存成功', icon: 'success' })
    closeEdit()
  } catch (e) {
    uni.showToast({ title: e.message || '保存失败', icon: 'none' })
  } finally {
    saving.value = false
  }
}

const confirmUnbind = (device) => {
  unbindTarget.value = device
  unbindModal.value?.open()
}

const doUnbind = async () => {
  if (!unbindTarget.value) return
  try {
    await deviceStore.unbindDevice(unbindTarget.value.id)
    uni.showToast({ title: '解绑成功', icon: 'success' })
  } catch (e) {
    uni.showToast({ title: e.message || '解绑失败', icon: 'none' })
  } finally {
    unbindTarget.value = null
    unbindModal.value?.close()
  }
}

const goBindDevice = () => uni.navigateTo({ url: '/pages/device/bind' })
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 120rpx 0;
  gap: 20rpx;

  .loading-text {
    font-size: 26rpx;
    color: #8E8E93;
  }
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 120rpx 40rpx;

  .empty-text {
    font-size: 28rpx;
    color: #8E8E93;
    margin-top: 24rpx;
  }
}

.scroll-content {
  height: calc(100vh - 88rpx);
}

.device-list {
  padding: 24rpx 32rpx 0;
  display: flex;
  flex-direction: column;
  gap: 24rpx;
}

.device-card {
  background-color: #fff;
  border-radius: 36rpx;
  padding: 32rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.03);

  .card-header {
    display: flex;
    align-items: center;
    gap: 20rpx;
    margin-bottom: 28rpx;

    .device-icon-box {
      width: 88rpx;
      height: 88rpx;
      border-radius: 24rpx;
      background-color: #F2F2F7;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;

      &.charging { background-color: #E5F2FF; }
      &.online { background-color: #EBF9EE; }
      &.fault { background-color: #FFF2F0; }
    }

    .device-title {
      flex: 1;
      display: flex;
      align-items: center;
      gap: 12rpx;
      flex-wrap: wrap;

      .device-name {
        font-size: 32rpx;
        font-weight: 700;
        color: #1C1C1E;
      }

      .status-tag {
        font-size: 20rpx;
        font-weight: 600;
        padding: 4rpx 14rpx;
        border-radius: 8rpx;
      }
    }
  }

  .info-rows {
    background-color: #F9F9FB;
    border-radius: 20rpx;
    padding: 8rpx 24rpx;
    margin-bottom: 28rpx;

    .info-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 16rpx 0;
      border-bottom: 1rpx solid #F2F2F7;

      &:last-child { border-bottom: none; }

      .info-label {
        font-size: 26rpx;
        color: #8E8E93;
        font-weight: 500;
      }

      .info-value {
        font-size: 26rpx;
        color: #1C1C1E;
        font-weight: 600;
        max-width: 380rpx;
        text-align: right;

        &.mono { font-family: monospace; font-size: 22rpx; }
        &.placeholder { color: #C7C7CC; font-weight: 400; }
      }
    }
  }

  .action-row {
    display: flex;
    gap: 20rpx;

    .action-btn {
      flex: 1;
      height: 80rpx;
      border-radius: 20rpx;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 10rpx;

      text {
        font-size: 26rpx;
        font-weight: 600;
      }

      &:active { opacity: 0.7; }
    }

    .edit-btn {
      background-color: #E5F2FF;
      text { color: #007AFF; }
    }

    .unbind-btn {
      background-color: #FFF2F0;
      text { color: #FF3B30; }
    }
  }
}

.add-wrap {
  padding: 24rpx 32rpx;

  .add-device-btn {
    height: 100rpx;
    background-color: #fff;
    border-radius: 32rpx;
    border: 2rpx dashed #007AFF;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12rpx;
    box-shadow: 0 4rpx 12rpx rgba(0,0,0,0.02);

    &:active { opacity: 0.7; }

    text {
      font-size: 28rpx;
      font-weight: 600;
      color: #007AFF;
    }
  }
}

.bottom-spacer { height: 60rpx; }

.popup-content {
  padding: 40rpx 40rpx calc(env(safe-area-inset-bottom) + 40rpx);

  .popup-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 40rpx;

    .popup-title {
      font-size: 36rpx;
      font-weight: 700;
      color: #1C1C1E;
    }

    .popup-close {
      width: 60rpx;
      height: 60rpx;
      display: flex;
      align-items: center;
      justify-content: center;
    }
  }

  .form-group {
    margin-bottom: 32rpx;

    .form-label {
      display: block;
      font-size: 26rpx;
      color: #8E8E93;
      font-weight: 600;
      margin-bottom: 16rpx;
    }
  }

  .type-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 16rpx;

    .type-chip {
      padding: 14rpx 28rpx;
      border-radius: 16rpx;
      background-color: #F2F2F7;
      border: 2rpx solid transparent;

      text {
        font-size: 26rpx;
        color: #3A3A3C;
        font-weight: 600;
      }

      &.active {
        background-color: #E5F2FF;
        border-color: #007AFF;

        text { color: #007AFF; }
      }
    }
  }
}
</style>
