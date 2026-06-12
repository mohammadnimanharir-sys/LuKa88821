<template>
  <view class="status-card" :class="statusInfo.class">
    <view class="main-info">
      <view class="status-badge" :class="statusInfo.class">
        <uv-icon class="status-icon-text" :name="statusInfo.iconName" color="#fff" :size="16" />
        <text class="status-text">{{ statusInfo.label }}</text>
      </view>
      <!-- 故障状态下显示切断原因 -->
      <view v-if="displayStatus === 'fault' && cutoffReason" class="cutoff-reason-tag">
        <text class="cutoff-reason-text">{{ cutoffReason }}</text>
      </view>
      <view class="pulse-container" v-if="(displayStatus || data.status) === 'charging'">
        <view class="pulse-ring"></view>
        <view class="pulse-dot"></view>
      </view>
    </view>

    <view class="divider"></view>

    <view class="stats-row">
      <view class="stat-item">
        <text class="stat-label">已充电量</text>
        <view class="value-group">
          <text class="stat-value">{{ formatKwh(data.charged_kwh) }}</text>
          <text class="stat-unit">kWh</text>
        </view>
      </view>
      <view class="stat-item">
        <text class="stat-label">充电时长</text>
        <view class="value-group">
          <text class="stat-value">{{ formatDuration(data.duration) }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  data: {
    type: Object,
    default: () => ({})
  },
  // 直接接收状态值（优先级最高），不走 computed 派生链
  displayStatus: {
    type: String,
    default: null
  },
  cutoffReason: {
    type: String,
    default: ''
  }
})

const statusInfo = computed(() => {
  // displayStatus 有值时直接用（点击切断时立即生效）
  const s = props.displayStatus || props.data.status
  const config = {
    charging: { label: '正在充电', iconName: 'reload', class: 'charging' },
    stopped:  { label: '充电停止', iconName: 'checkmark-circle-fill', class: 'stopped' },
    offline:  { label: '设备离线', iconName: 'close-circle-fill', class: 'offline' },
    fault:    { label: '设备故障', iconName: 'warning-fill', class: 'fault' }
  }
  return config[s] || { label: '未知状态', iconName: 'question-circle', class: 'unknown' }
})

const formatKwh = (val) => (val != null ? Number(val).toFixed(2) : '0.00')

const formatDuration = (seconds) => {
  // 防御性处理：防止传入毫秒级时间戳或异常大值
  let sec = Number(seconds)
  if (!Number.isFinite(sec) || sec <= 0) return '00:00:00'
  // 若传入的是毫秒级时间戳（> 1e9，约 2001 年后的秒数），转换为秒
  if (sec > 1e12) {
    sec = Math.floor(sec / 1000)
  }
  // 若值仍然过大（超过 30 天），视为异常数据
  if (sec > 2592000) {
    console.warn('[StatusCard] 异常 duration 值:', seconds)
    return '00:00:00'
  }
  const h = Math.floor(sec / 3600)
  const m = Math.floor((sec % 3600) / 60)
  const s = Math.floor(sec % 60)
  return [h, m, s].map(v => String(v).padStart(2, '0')).join(':')
}
</script>

<style lang="scss" scoped>
.status-card {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 40rpx;
  box-shadow: 0 4rpx 24rpx rgba(0,0,0,0.06);
  position: relative;
  overflow: hidden;

  &.charging {
    background: linear-gradient(135deg, #ffffff 0%, #f0f7ff 100%);
  }

  &.offline {
    background: linear-gradient(135deg, #ffffff 0%, #f5f5f5 100%);
  }
}

.main-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32rpx;
}

.status-badge {
  display: flex;
  align-items: center;
  gap: 8rpx;
  padding: 12rpx 24rpx;
  border-radius: 100rpx;
  
  .status-icon-text {
    font-size: 24rpx;
    color: #fff;
    font-weight: bold;
  }

  .status-text {
    font-size: 28rpx;
    font-weight: 600;
    color: #fff;
  }
  
  &.charging { background-color: #007AFF; }
  &.stopped { background-color: #34C759; }
  &.offline { background-color: #8E8E93; }
  &.fault { background-color: #FF3B30; }
  &.unknown { background-color: #8E8E93; }
}

.cutoff-reason-tag {
  margin-top: 12rpx;
  background-color: rgba(255, 59, 48, 0.1);
  border: 1rpx solid rgba(255, 59, 48, 0.3);
  border-radius: 100rpx;
  padding: 6rpx 20rpx;
  align-self: flex-start;

  .cutoff-reason-text {
    font-size: 22rpx;
    color: #FF3B30;
    font-weight: 600;
  }
}

.pulse-container {
  position: relative;
  width: 40rpx;
  height: 40rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

.pulse-ring {
  position: absolute;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  background-color: #007AFF;
  opacity: 0.4;
  animation: pulse-animation 2s infinite;
}

.pulse-dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
  background-color: #007AFF;
  z-index: 1;
}

@keyframes pulse-animation {
  0% { transform: scale(0.5); opacity: 0.8; }
  100% { transform: scale(2.5); opacity: 0; }
}

.divider {
  height: 1rpx;
  background-color: #F2F2F7;
  margin-bottom: 32rpx;
}

.stats-row {
  display: flex;
  justify-content: space-between;
}

.stat-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
  
  .stat-label {
    font-size: 26rpx;
    color: #8E8E93;
    font-weight: 500;
  }
  
  .value-group {
    display: flex;
    align-items: baseline;
    gap: 4rpx;
  }
  
  .stat-value {
    font-size: 48rpx;
    font-weight: 700;
    color: #1C1C1E;
    font-family: 'PingFang SC', sans-serif;
  }
  
  .stat-unit {
    font-size: 26rpx;
    color: #8E8E93;
    font-weight: 600;
  }
}
</style>
