<template>
  <view class="container">
    <!-- 自定义导航栏 -->
    <uv-navbar 
      title="设备详情" 
      :fixed="true" 
      :placeholder="true"
      bg-color="transparent"
      :title-style="{ fontWeight: 'bold', color: '#fff' }"
      left-icon-color="#fff"
      autoBack
    />

    <view v-if="loading && !device" class="loading-state">
      <uv-skeleton :loading="true" :rows="10" border-radius="24rpx" />
    </view>

    <scroll-view v-else-if="device" scroll-y class="scroll-content">
      <!-- 状态英雄背景 -->
      <view class="hero-bg" :class="device.status">
        <view class="glow-orb"></view>
      </view>

      <view class="hero-content">
        <!-- 状态核心卡片 -->
        <view class="status-card">
          <view class="icon-wrap" :class="{ 'pulse': device.status === 'charging' || device.status === 'online' }">
            <text class="status-icon-text">{{ statusIconText(device.status) }}</text>
          </view>
          <text class="status-label">{{ statusLabel(device.status) }}</text>
          <text class="device-id-text">ID: {{ device.device_id }}</text>
        </view>

        <!-- 基本信息卡片 -->
        <view class="info-section">
          <view class="section-title">基本信息</view>
          <view class="info-list-card">
            <view class="info-item">
              <view class="item-left">
                <uv-icon class="item-icon-text" name="edit-pen" color="#8E8E93" :size="18" />
                <text class="item-label">设备名称</text>
              </view>
              <text class="item-value">{{ device.device_name || '未命名' }}</text>
            </view>
            <view class="info-item">
              <view class="item-left">
                <uv-icon class="item-icon-text" name="tags" color="#8E8E93" :size="18" />
                <text class="item-label">设备类型</text>
              </view>
              <text class="item-value">{{ device.device_type }}</text>
            </view>
            <view class="info-item">
              <view class="item-left">
                <uv-icon class="item-icon-text" name="map" color="#8E8E93" :size="18" />
                <text class="item-label">安装位置</text>
              </view>
              <text class="item-value">{{ device.location || '未设置' }}</text>
            </view>
          </view>
        </view>

        <!-- 状态记录卡片 -->
        <view class="info-section">
          <view class="section-title">时间记录</view>
          <view class="info-list-card">
            <view class="info-item">
              <view class="item-left">
                <uv-icon class="item-icon-text" name="calendar" color="#8E8E93" :size="18" />
                <text class="item-label">绑定时间</text>
              </view>
              <text class="item-value">{{ formatTime(device.bind_time) }}</text>
            </view>
            <view class="info-item">
              <view class="item-left">
                <uv-icon class="item-icon-text" name="clock" color="#8E8E93" :size="18" />
                <text class="item-label">最后在线</text>
              </view>
              <text class="item-value">{{ formatTime(device.last_online) }}</text>
            </view>
          </view>
        </view>

        <!-- 操作面板 -->
        <view class="action-section">
          <view class="action-grid">
            <view class="action-btn primary" @click="goRealtime">
              <uv-icon class="action-icon-text" name="eye-fill" color="#fff" :size="26" />
              <text>实时监控</text>
            </view>
            <view class="action-btn secondary" @click="goHistory">
              <uv-icon class="action-icon-text" name="file-text" color="#007AFF" :size="26" />
              <text>充电记录</text>
            </view>
          </view>
          
          <view class="unbind-btn-wrap">
            <uv-button
              type="error"
              plain
              @click="confirmUnbind"
              shape="circle"
              :custom-style="{ height: '100rpx', fontSize: '30rpx', fontWeight: '600', border: 'none', backgroundColor: 'rgba(255, 59, 48, 0.05)', color: '#FF3B30' }"
            >
              <uv-icon class="btn-icon-text" name="trash" color="#FF3B30" :size="20" />
              解除设备绑定
            </uv-button>
          </view>
        </view>
      </view>
      
      <view class="safe-area-inset-bottom"></view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useDeviceStore } from '@/store'
import { getDeviceDetail } from '@/api/device'
import { DEVICE_STATUS_LABEL } from '@/utils/constants'

const id = ref('')
const device = ref(null)
const loading = ref(false)
const deviceStore = useDeviceStore()

const statusLabel = (s) => DEVICE_STATUS_LABEL[s] || s
const statusIconText = (s) => {
  const icons = {
    online: '联',
    charging: '充',
    offline: '离',
    fault: '故'
  }
  return icons[s] || '?'
}

const formatTime = (ts) => {
  if (!ts) return '--'
  const d = new Date(ts)
  return `${d.getFullYear()}/${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const loadDevice = async () => {
  loading.value = true
  try {
    device.value = await getDeviceDetail(id.value)
  } catch (e) {
    uni.showToast({ title: '加载失败', icon: 'none' })
  } finally {
    loading.value = false
  }
}

const goRealtime = () => {
  if (device.value) deviceStore.setCurrentDevice(device.value)
  uni.navigateTo({ url: `/pages/realtime/index?id=${device.value.id}&device_id=${device.value.device_id}` })
}

const goHistory = () => {
  uni.navigateTo({ url: `/pages/history/index?device_id=${device.value.device_id}` })
}

const confirmUnbind = () => {
  uni.showModal({
    title: '确认解绑',
    content: '解绑后将无法监控该设备，所有历史数据将保留在云端。确认继续？',
    confirmColor: '#FF3B30',
    cancelColor: '#8E8E93',
    success: async ({ confirm }) => {
      if (!confirm) return
      uni.showLoading({ title: '正在处理...' })
      try {
        await deviceStore.unbindDevice(device.value.id)
        uni.showToast({ title: '解绑成功', icon: 'success' })
        setTimeout(() => uni.navigateBack(), 1500)
      } catch (e) {
        uni.showToast({ title: e.message || '操作失败', icon: 'none' })
      } finally {
        uni.hideLoading()
      }
    }
  })
}

onLoad((options) => {
  id.value = options.id
  loadDevice()
})
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
  position: relative;
}

.scroll-content {
  height: 100vh;
}

.hero-bg {
  height: 500rpx;
  width: 100%;
  position: absolute;
  top: 0;
  left: 0;
  transition: background 0.5s ease;
  overflow: hidden;

  &.online { background: linear-gradient(180deg, #34C759 0%, #F2F2F7 100%); }
  &.charging { background: linear-gradient(180deg, #007AFF 0%, #F2F2F7 100%); }
  &.offline { background: linear-gradient(180deg, #8E8E93 0%, #F2F2F7 100%); }
  &.fault { background: linear-gradient(180deg, #FF3B30 0%, #F2F2F7 100%); }

  .glow-orb {
    position: absolute;
    top: -100rpx;
    right: -100rpx;
    width: 400rpx;
    height: 400rpx;
    background: radial-gradient(circle, rgba(255,255,255,0.3) 0%, transparent 70%);
  }
}

.hero-content {
  position: relative;
  z-index: 1;
  padding: 180rpx 40rpx 40rpx;
}

.status-card {
  background-color: #fff;
  border-radius: 48rpx;
  padding: 60rpx 40rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  box-shadow: 0 10rpx 40rpx rgba(0,0,0,0.05);
  margin-bottom: 40rpx;

  .icon-wrap {
    width: 160rpx;
    height: 160rpx;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 30rpx;
    background-color: #8E8E93;
    transition: background 0.5s;

    .status-icon-text {
      font-size: 64rpx;
      color: #fff;
      font-weight: 800;
    }

    .online & { background-color: #34C759; }
    .charging & { background-color: #007AFF; }
    .fault & { background-color: #FF3B30; }

    &.pulse {
      animation: status-pulse 2s infinite;
    }
  }

  .status-label {
    font-size: 44rpx;
    font-weight: 800;
    color: #1C1C1E;
    margin-bottom: 12rpx;
  }

  .device-id-text {
    font-size: 26rpx;
    color: #8E8E93;
    font-weight: 500;
  }
}

@keyframes status-pulse {
  0% { box-shadow: 0 0 0 0 rgba(0, 122, 255, 0.4); }
  70% { box-shadow: 0 0 0 20rpx rgba(0, 122, 255, 0); }
  100% { box-shadow: 0 0 0 0 rgba(0, 122, 255, 0); }
}

.info-section {
  margin-bottom: 40rpx;
}

.section-title {
  font-size: 28rpx;
  font-weight: 700;
  color: #8E8E93;
  margin-bottom: 16rpx;
  padding-left: 10rpx;
  text-transform: uppercase;
  letter-spacing: 1rpx;
}

.info-list-card {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 0 30rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.02);

  .info-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 32rpx 0;
    border-bottom: 1rpx solid #F2F2F7;

    &:last-child { border-bottom: none; }

    .item-left {
      display: flex;
      align-items: center;
      gap: 16rpx;

      .item-icon-text {
        font-size: 24rpx;
        color: #8E8E93;
        font-weight: bold;
        width: 36rpx;
        text-align: center;
      }

      .item-label {
        font-size: 30rpx;
        color: #3A3A3C;
        font-weight: 500;
      }
    }

    .item-value {
      font-size: 30rpx;
      color: #1C1C1E;
      font-weight: 600;
    }
  }
}

.action-section {
  margin-top: 60rpx;
  display: flex;
  flex-direction: column;
  gap: 30rpx;
}

.action-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24rpx;
}

.action-btn {
  height: 120rpx;
  border-radius: 32rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  font-size: 26rpx;
  font-weight: 700;
  transition: transform 0.2s;

  &:active { transform: scale(0.96); }

  &.primary {
    background: linear-gradient(135deg, #007AFF, #0056B3);
    color: #fff;
    box-shadow: 0 8rpx 20rpx rgba(0, 122, 255, 0.2);
  }

  &.secondary {
    background-color: #fff;
    color: #007AFF;
    border: 1rpx solid #F2F2F7;
  }
}

.action-icon-text {
  font-size: 32rpx;
  font-weight: 800;
  margin-bottom: 4rpx;
}

.btn-icon-text {
  font-size: 28rpx;
  font-weight: 800;
  margin-right: 12rpx;
}

.unbind-btn-wrap {
  margin-top: 20rpx;
}

.loading-state {
  padding: 200rpx 40rpx;
}

.safe-area-inset-bottom {
  height: env(safe-area-inset-bottom);
  padding-bottom: 40rpx;
}
</style>
