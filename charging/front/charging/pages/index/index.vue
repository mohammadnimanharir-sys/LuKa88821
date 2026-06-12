<template>
  <view class="container">
    <!-- 自定义导航栏 -->
    <uv-navbar 
      title="智安充电卫士" 
      :fixed="true" 
      :placeholder="true"
      bg-color="#F2F2F7"
      title-style="font-weight: bold; color: #1C1C1E; font-size: 34rpx;"
      left-icon=""
    />

    <!-- 用户欢迎区 -->
    <view class="header-section">
      <view class="user-info">
        <view class="text-content">
          <text class="greeting">你好, {{ userInfo?.nickname || '车主' }}</text>
          <text class="sub-text">让每一刻充电都安心</text>
        </view>
        <view class="avatar-wrap">
          <uv-avatar 
            :src="userInfo?.avatar" 
            size="55" 
            shape="circle"
            custom-style="border: 4rpx solid #fff; box-shadow: 0 8rpx 20rpx rgba(0,0,0,0.08);"
          />
        </view>
      </view>
    </view>

    <!-- 数据概览 (苹果风卡片) -->
    <view class="stats-container">
      <view class="stat-card main-stat">
        <view class="stat-info">
          <text class="stat-label">正在充电</text>
          <text class="stat-value primary">{{ chargingCount }}</text>
        </view>
        <view class="stat-icon bg-blue-grad" @click.stop="refreshHome">
          <uv-loading-icon v-if="refreshing" color="#fff" :size="28" />
          <uv-icon v-else class="stat-icon-text white" name="reload" color="#fff" :size="28" />
        </view>
      </view>
      <view class="stat-row">
        <view class="stat-card flex-1" @click="goAlert">
          <view class="stat-info">
            <text class="stat-label">异常预警</text>
            <text class="stat-value" :class="{ 'danger': unreadAlertCount > 0 }">{{ unreadAlertCount }}</text>
          </view>
          <view class="stat-icon bg-red-light">
            <uv-icon class="stat-icon-text" name="warning-fill" :color="unreadAlertCount > 0 ? '#FF3B30' : '#FF9500'" :size="28" />
          </view>
        </view>
        <view class="stat-card flex-1" @click="goDeviceManage">
          <view class="stat-info">
            <text class="stat-label">设备总数</text>
            <text class="stat-value">{{ deviceList.length }}</text>
          </view>
          <view class="stat-icon bg-gray-light">
            <uv-icon class="stat-icon-text gray" name="grid" color="#8E8E93" :size="28" />
          </view>
        </view>
      </view>
    </view>

    <!-- 设备列表区 -->
    <view class="section-header">
      <text class="section-title">我的设备</text>
      <view class="add-btn" @click="goBindDevice">
        <uv-icon name="plus" color="#007AFF" :size="18" :bold="true" />
        <text>添加</text>
      </view>
    </view>

    <view v-if="loading" class="loading-state">
      <view class="loading-wrap">
        <uv-loading-icon color="#007AFF" :size="48" />
        <text class="loading-text">正在获取设备列表...</text>
      </view>
    </view>

    <view v-else-if="deviceList.length === 0" class="empty-state">
      <view class="empty-icon-circle">
        <uv-icon class="empty-icon-text" name="empty-wifi-off" color="#C7C7CC" :size="56" />
      </view>
      <text class="empty-text">尚未绑定任何充电设备</text>
      <uv-button 
        text="立即绑定" 
        color="linear-gradient(135deg, #007AFF, #0056b3)"
        custom-style="margin-top: 40rpx; width: 320rpx; height: 88rpx; border-radius: 24rpx; font-weight: 600;"
        @click="goBindDevice"
      />
    </view>

    <view v-else class="device-list">
      <view 
        v-for="device in deviceList" 
        :key="device.id" 
        class="device-card-modern"
        @click="goRealtime(device)"
      >
        <view class="card-body">
          <view class="device-icon-box" :class="device.status">
            <uv-icon
              class="device-icon-text"
              :name="statusIconName(device.status)"
              :color="statusColor(device.status)"
              :size="36"
            />
          </view>
          <view class="device-main-info">
            <view class="name-line">
              <text class="device-name">{{ device.device_name || '未命名设备' }}</text>
              <view class="status-tag" :style="{ backgroundColor: statusColor(device.status) + '15', color: statusColor(device.status) }">
                {{ statusLabel(device.status) }}
              </view>
            </view>
            <view class="id-line">
              <text>SN: {{ device.device_id }}</text>
              <text class="dot">·</text>
              <text>{{ device.location || '未知位置' }}</text>
            </view>
          </view>
          <uv-icon name="arrow-right" color="#C7C7CC" :size="20" />
        </view>
        <view class="card-footer">
          <view class="time-info">
          <uv-icon class="time-icon-text" name="clock" color="#AEAEB2" :size="14" />
            <text>{{ formatTime(device.last_online) }}</text>
          </view>
          <view class="action-text">查看详情</view>
        </view>
      </view>
    </view>

    <!-- 快捷功能 (网格布局) -->
    <view class="section-header">
      <text class="section-title">常用工具</text>
    </view>
    <view class="tools-grid">
      <view class="tool-item" @click="goHistory()">
        <view class="tool-icon bg-green-light">
          <uv-icon class="tool-icon-text green" name="file-text" color="#34C759" :size="34" />
        </view>
        <text class="tool-label">充电历史</text>
      </view>
      <view class="tool-item" @click="goAlert">
        <view class="tool-icon bg-orange-light">
          <uv-icon class="tool-icon-text orange" name="warning-fill" color="#FF9500" :size="34" />
        </view>
        <text class="tool-label">预警记录</text>
      </view>
      <view class="tool-item" @click="goVehicle">
        <view class="tool-icon bg-blue-light">
          <uv-icon class="tool-icon-text blue" name="car-fill" color="#007AFF" :size="34" />
        </view>
        <text class="tool-label">车辆管理</text>
      </view>
      <view class="tool-item" @click="goProfile">
        <view class="tool-icon bg-purple-light">
          <uv-icon class="tool-icon-text purple" name="server-man" color="#AF52DE" :size="34" />
        </view>
        <text class="tool-label">个人中心</text>
      </view>
    </view>
    
    <view class="bottom-spacer"></view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onShow, onHide, onPullDownRefresh } from '@dcloudio/uni-app'
import { useUserStore, useDeviceStore, useWebsocketStore } from '@/store'
import { DEVICE_STATUS_LABEL, DEVICE_STATUS_COLOR } from '@/utils/constants'

// 设备状态轮询间隔（秒）—— 作为 WebSocket 的兜底
const STATUS_POLL_INTERVAL = 10000

const userStore = useUserStore()
const deviceStore = useDeviceStore()
const wsStore = useWebsocketStore()

const userInfo = computed(() => userStore.userInfo)
const unreadAlertCount = computed(() => userStore.unreadAlertCount)
const deviceList = computed(() => deviceStore.deviceList)
const chargingCount = computed(() => {
  return deviceList.value.filter(d => d.status === 'charging').length
})

const loading = ref(false)
const refreshing = ref(false)
let pollTimer = null

/** 静默轮询设备状态（不影响页面 loading 状态） */
const startStatusPoll = () => {
  stopStatusPoll()
  pollTimer = setInterval(() => {
    deviceStore.refreshDeviceStatus().catch(() => {})
  }, STATUS_POLL_INTERVAL)
}

const stopStatusPoll = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const loadDevices = async ({ force } = {}) => {
  const hasCache = Array.isArray(deviceStore.deviceList) && deviceStore.deviceList.length > 0
  if (force || !hasCache) {
    loading.value = true
    try {
      await deviceStore.fetchDeviceList()
    } catch (_) {
    } finally {
      loading.value = false
    }
    return
  }

  await deviceStore.refreshDeviceStatus().catch(() => {})
  // 连接全局状态监听，实时接收设备状态变更
  if (!wsStore.connected) {
    wsStore.connect('__global__')
  }
}

onShow(() => {
  // 每次进入首页都强制刷新设备列表，避免展示 storage 缓存中的脏状态（如上次充电中）
  loadDevices({ force: true }).catch(() => {})
  userStore.fetchUnreadAlertCount().catch(() => {})
  // 启动轮询兜底，即使 WebSocket 断连也能自动更新状态
  startStatusPoll()
})

onHide(() => {
  // 离开页面时断开全局连接，节省资源
  wsStore.disconnect()
  stopStatusPoll()
})

onPullDownRefresh(async () => {
  await loadDevices({ force: true })
  uni.stopPullDownRefresh()
})

const statusColor = (s) => DEVICE_STATUS_COLOR[s] || '#8E8E93'
const statusLabel = (s) => DEVICE_STATUS_LABEL[s] || '未知'
const statusIconName = (s) => {
  if (s === 'charging') return 'reload'
  if (s === 'online') return 'checkmark-circle-fill'
  if (s === 'offline') return 'close-circle-fill'
  if (s === 'fault') return 'warning-fill'
  return 'question-circle'
}

const formatTime = (ts) => {
  if (!ts) return '未在线'
  const d = new Date(ts)
  const now = new Date()
  const isToday = d.toDateString() === now.toDateString()
  if (isToday) {
    return `今天 ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  }
  return `${d.getMonth() + 1}/${d.getDate()} ${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`
}

const goRealtime = (device) => {
  deviceStore.setCurrentDevice(device)
  uni.navigateTo({ url: `/pages/realtime/index?id=${device.id}&device_id=${device.device_id}` })
}

const goHistory = (device) => {
  const q = device ? `?device_id=${device.device_id}` : ''
  uni.navigateTo({ url: `/pages/history/index${q}` })
}

const goBindDevice = () => uni.navigateTo({ url: '/pages/device/bind' })
const goAlert = () => uni.switchTab({ url: '/pages/alert/index' })
const goVehicle = () => uni.switchTab({ url: '/pages/vehicle/index' })
const goProfile = () => uni.switchTab({ url: '/pages/profile/index' })

const refreshHome = async () => {
  if (refreshing.value) return
  refreshing.value = true
  try {
    // 静默刷新，不触发全页 loading 遮罩
    await Promise.all([
      deviceStore.fetchDeviceList().catch(() => {}),
      userStore.fetchUnreadAlertCount().catch(() => {})
    ])
  } finally {
    refreshing.value = false
  }
}

const goDeviceManage = () => uni.navigateTo({ url: '/pages/device/manage' })

</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
  padding: 0 32rpx;
}

.header-section {
  padding: 30rpx 0 40rpx;
  
  .user-info {
    display: flex;
    justify-content: space-between;
    align-items: center;
    
    .text-content {
      .greeting {
        display: block;
        font-size: 48rpx;
        font-weight: 700;
        color: #1C1C1E;
        letter-spacing: -1rpx;
      }
      .sub-text {
        font-size: 26rpx;
        color: #8E8E93;
        margin-top: 6rpx;
        font-weight: 500;
      }
    }
  }
}

.stats-container {
  margin-bottom: 48rpx;
  display: flex;
  flex-direction: column;
  gap: 20rpx;

  .stat-card {
    background-color: #fff;
    border-radius: 32rpx;
    padding: 32rpx;
    display: flex;
    justify-content: space-between;
    align-items: center;
    box-shadow: 0 4rpx 20rpx rgba(0,0,0,0.03);
    
    &.main-stat {
      background: linear-gradient(135deg, #ffffff 0%, #f5faff 100%);
      border: 1rpx solid rgba(0, 122, 255, 0.05);
      
      .stat-value.primary {
        color: #007AFF;
        font-size: 56rpx;
      }
    }
    
    .stat-info {
      display: flex;
      flex-direction: column;
      
      .stat-label {
        font-size: 24rpx;
        color: #8E8E93;
        font-weight: 600;
        margin-bottom: 8rpx;
      }
      
      .stat-value {
        font-size: 44rpx;
        font-weight: 700;
        color: #1C1C1E;
        
        &.danger { color: #FF3B30; }
      }
    }
    
    .stat-icon {
      width: 88rpx;
      height: 88rpx;
      border-radius: 26rpx;
      display: flex;
      align-items: center;
      justify-content: center;
      
      &.bg-blue-grad { background: linear-gradient(135deg, #007AFF, #0056b3); }
      &.bg-red-light { background-color: #FFF2F0; }
      &.bg-gray-light { background-color: #F2F2F7; }

      .stat-icon-text {
        font-size: 32rpx;
        font-weight: 700;
        
        &.white { color: #fff; }
        &.danger { color: #FF3B30; }
        &.gray { color: #8E8E93; }
      }
    }
  }
  
  .stat-row {
    display: flex;
    gap: 20rpx;
    
    .flex-1 { flex: 1; }
  }
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24rpx;
  padding: 0 4rpx;
  
  .section-title {
    font-size: 34rpx;
    font-weight: 700;
    color: #1C1C1E;
  }
  
  .add-btn {
    display: flex;
    align-items: center;
    gap: 8rpx;
    background-color: #fff;
    padding: 10rpx 24rpx;
    border-radius: 100rpx;
    box-shadow: 0 4rpx 12rpx rgba(0,0,0,0.03);

    text {
      font-size: 24rpx;
      font-weight: 600;
      color: #007AFF;
    }
  }
}

.device-card-modern {
  background-color: #fff;
  border-radius: 36rpx;
  padding: 32rpx;
  margin-bottom: 24rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.03);
  transition: all 0.2s ease;
  
  &:active {
    transform: scale(0.98);
    background-color: #FAFAFA;
  }
  
  .card-body {
    display: flex;
    align-items: center;
    gap: 24rpx;
    margin-bottom: 24rpx;
    
    .device-icon-box {
      width: 100rpx;
      height: 100rpx;
      border-radius: 28rpx;
      display: flex;
      align-items: center;
      justify-content: center;
      background-color: #F2F2F7;
      
      &.charging { background-color: #E5F2FF; }
      &.online { background-color: #EBF9EE; }
      &.offline { background-color: #F2F2F7; }

      .device-icon-text {
        font-size: 36rpx;
        font-weight: 700;
      }
    }
    
    .device-main-info {
      flex: 1;
      
      .name-line {
        display: flex;
        align-items: center;
        gap: 12rpx;
        margin-bottom: 6rpx;
        
        .device-name {
          font-size: 32rpx;
          font-weight: 700;
          color: #1C1C1E;
        }
        
        .status-tag {
          font-size: 20rpx;
          font-weight: 600;
          padding: 4rpx 12rpx;
          border-radius: 8rpx;
        }
      }
      
      .id-line {
        font-size: 24rpx;
        color: #8E8E93;
        display: flex;
        align-items: center;
        
        .dot { margin: 0 8rpx; }
      }
    }

    .arrow-icon-text {
      font-size: 28rpx;
      color: #C7C7CC;
      font-weight: 400;
    }
  }
  
  .card-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 24rpx;
    border-top: 1rpx solid #F2F2F7;
    
    .time-info {
      display: flex;
      align-items: center;
      gap: 8rpx;
      font-size: 22rpx;
      color: #AEAEB2;

      .time-icon-text {
        font-size: 20rpx;
        font-weight: 700;
        color: #AEAEB2;
      }
    }
    
    .action-text {
      font-size: 22rpx;
      color: #007AFF;
      font-weight: 600;
    }
  }
}

.tools-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20rpx;
  margin-bottom: 60rpx;
  
  .tool-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16rpx;
    
    .tool-icon {
      width: 100rpx;
      height: 100rpx;
      border-radius: 30rpx;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 4rpx 12rpx rgba(0,0,0,0.02);
      
      &.bg-green-light { background-color: #EBF9EE; }
      &.bg-orange-light { background-color: #FFF7EB; }
      &.bg-blue-light { background-color: #E5F2FF; }
      &.bg-purple-light { background-color: #F5EEFF; }

      .tool-icon-text {
        font-size: 40rpx;
        font-weight: 700;
        
        &.green { color: #34C759; }
        &.orange { color: #FF9500; }
        &.blue { color: #007AFF; }
        &.purple { color: #AF52DE; }
      }
    }
    
    .tool-label {
      font-size: 22rpx;
      color: #3A3A3C;
      font-weight: 500;
    }
  }
}

.loading-state {
  padding: 100rpx 0;
  display: flex;
  justify-content: center;
  
  .loading-wrap {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16rpx;
    
    .loading-text {
      font-size: 24rpx;
      color: #8E8E93;
      font-weight: 500;
    }
  }
}

.empty-state {
  padding: 80rpx 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  
  .empty-icon-circle {
    width: 160rpx;
    height: 160rpx;
    background-color: #fff;
    border-radius: 80rpx;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 30rpx;
    box-shadow: 0 8rpx 24rpx rgba(0,0,0,0.03);

    .empty-icon-text {
      font-size: 60rpx;
      font-weight: 700;
      color: #C7C7CC;
    }
  }
  
  .empty-text {
    font-size: 28rpx;
    color: #8E8E93;
    font-weight: 500;
  }
}

.bottom-spacer {
  height: 40rpx;
}
</style>
