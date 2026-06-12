<template>
  <view class="container">
    <!-- 顶部导航栏 -->
    <uv-navbar 
      title="我的车辆" 
      :fixed="true" 
      :placeholder="true"
      bg-color="#F2F2F7"
      :title-style="{ fontWeight: 'bold', color: '#1C1C1E' }"
    />

    <scroll-view scroll-y class="scroll-content" refresher-enabled :refresher-triggered="refreshing" @refresherrefresh="onRefresh">
      <!-- 页面头部 -->
      <view class="page-header">
        <view class="header-main">
          <view class="title-wrap">
            <text class="title">车辆档案</text>
            <text class="subtitle">电池健康度全量监控</text>
          </view>
          <view class="car-icon-bg">
            <uv-icon class="car-bg-icon" name="car-fill" color="rgba(0, 122, 255, 0.05)" :size="84" />
          </view>
        </view>

        <view class="header-stats" v-if="batteries.length > 0">
          <view class="stat-card">
            <text class="stat-value">{{ batteries.length }}</text>
            <text class="stat-label">总档案</text>
          </view>
          <view class="stat-card">
            <text class="stat-value" style="color: #34C759;">{{ healthyCount }}</text>
            <text class="stat-label">健康</text>
          </view>
          <view class="stat-card">
            <text class="stat-value" style="color: #FF3B30;">{{ warnCount }}</text>
            <text class="stat-label">预警</text>
          </view>
        </view>
      </view>

      <view v-if="loading && batteries.length === 0" class="loading-state">
        <uv-skeleton :loading="true" :rows="6" border-radius="32rpx" />
      </view>

      <view v-else-if="batteries.length === 0" class="empty-wrap">
        <uv-empty mode="car" text="暂无车辆电池档案" icon="https://cdn.uviewui.com/uview/empty/car.png" />
        <text class="empty-tip">充电后系统将自动为您建立健康档案</text>
      </view>

      <view v-else class="card-list">
        <view
          v-for="bat in batteries"
          :key="bat.id"
          class="battery-card"
          hover-class="card-hover"
          @click="goDetail(bat.id)"
        >
          <!-- 离线提示 -->
          <view v-if="bat.is_offline" class="offline-tag">
            <uv-icon class="offline-icon-text" name="close-circle-fill" color="#8E8E93" :size="16" />
            <text>设备离线</text>
          </view>

          <view class="card-header">
            <view class="health-badge" :style="{ backgroundColor: healthColor(bat.health_score, true) }">
              <text class="score" :style="{ color: healthColor(bat.health_score) }">{{ bat.health_score ?? '--' }}</text>
              <text class="label">SOH</text>
            </view>
            
            <view class="header-info">
              <view class="name-row">
                <text class="battery-name">{{ bat.battery_name || `电池 #${bat.id}` }}</text>
                <uv-tags
                  v-if="bat.need_replace"
                  text="建议更换"
                  type="error"
                  size="mini"
                  shape="circle"
                />
              </view>
              <view class="device-row">
                <uv-icon class="device-icon-text" name="grid" color="#AEAEB2" :size="16" />
                <text class="device-id">设备: {{ bat.device_id }}</text>
              </view>
            </view>
            
            <uv-icon class="arrow-icon-text" name="arrow-right" color="#C7C7CC" :size="18" />
          </view>

          <view class="card-meta">
            <view class="meta-item">
              <text class="meta-label">充电次数</text>
              <text class="meta-value">{{ bat.charge_count }} 次</text>
            </view>
            <view class="meta-item">
              <text class="meta-label">平均内阻</text>
              <text class="meta-value">{{ bat.avg_resistance ?? '--' }} mΩ</text>
            </view>
            <view class="meta-item">
              <text class="meta-label">最后更新</text>
              <text class="meta-value">{{ formatTime(bat.updated_at) }}</text>
            </view>
          </view>

          <!-- 维度条 -->
          <view class="dimension-section" v-if="bat.resistance_score != null">
            <view class="dim-row" v-for="dim in dimensions" :key="dim.key">
              <text class="dim-label">{{ dim.label }}</text>
              <view class="dim-bar-bg">
                <view 
                  class="dim-bar-fill" 
                  :style="{ width: (bat[dim.key] || 0) + '%', backgroundColor: dim.color }"
                ></view>
              </view>
              <text class="dim-score">{{ bat[dim.key] || 0 }}</text>
            </view>
          </view>
        </view>
      </view>

      <view class="safe-area-inset-bottom"></view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onShow, onPullDownRefresh } from '@dcloudio/uni-app'
import { getBatteries } from '@/api/battery'
import { useDeviceStore } from '@/store'

const batteries = ref([])
const loading = ref(false)
const refreshing = ref(false)

const dimensions = [
  { key: 'resistance_score', label: '内阻', color: '#007AFF' },
  { key: 'temp_score',       label: '温升', color: '#34C759' },
  { key: 'cycle_score',      label: '循环', color: '#FF9500' },
  { key: 'alert_score',      label: '预警', color: '#FF3B30' }
]

const healthyCount = computed(() => batteries.value.filter(b => (b.health_score ?? 0) >= 80).length)
const warnCount = computed(() => batteries.value.filter(b => (b.health_score ?? 100) < 60).length)

const loadBatteries = async () => {
  if (!refreshing.value) loading.value = true
  try {
    const list = await getBatteries()
    const deviceStore = useDeviceStore()
    // 确保设备列表已加载
    if (deviceStore.deviceList.length === 0) {
      await deviceStore.fetchDeviceList()
    }
    
    batteries.value = (list || []).map(bat => {
      // 兼容两种 ID 匹配模式
      const dev = deviceStore.deviceList.find(d => 
        String(d.device_id) === String(bat.device_id) || 
        String(d.id) === String(bat.device_id)
      )
      return { ...bat, is_offline: dev ? dev.status === 'offline' : false }
    })
  } catch (e) {
    uni.showToast({ title: '加载失败', icon: 'none' })
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

const onRefresh = () => {
  refreshing.value = true
  loadBatteries()
}

const healthColor = (score, isBg = false) => {
  if (!score && score !== 0) return isBg ? 'rgba(142, 142, 147, 0.1)' : '#8E8E93'
  if (score >= 80) return isBg ? 'rgba(52, 199, 89, 0.1)' : '#34C759'
  if (score >= 60) return isBg ? 'rgba(255, 149, 0, 0.1)' : '#FF9500'
  return isBg ? 'rgba(255, 59, 48, 0.1)' : '#FF3B30'
}

const formatTime = (ts) => {
  if (!ts) return '--'
  const d = new Date(ts)
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const goDetail = (id) => {
  uni.navigateTo({ url: `/pages/battery/detail?id=${id}` })
}

onShow(() => {
  loadBatteries()
})

onPullDownRefresh(() => {
  loadBatteries().finally(() => uni.stopPullDownRefresh())
})
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
}

.scroll-content {
  height: 100vh;
}

.page-header {
  padding: 40rpx 32rpx;
  
  .header-main {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 40rpx;
    position: relative;
    
    .title {
      font-size: 48rpx;
      font-weight: bold;
      color: #1C1C1E;
      display: block;
    }
    
    .subtitle {
      font-size: 28rpx;
      color: #8E8E93;
      margin-top: 8rpx;
      display: block;
    }
    
    .car-icon-bg {
      position: absolute;
      right: -20rpx;
      top: -20rpx;
      z-index: 0;

      .car-bg-icon {
        font-size: 160rpx;
        color: rgba(0, 122, 255, 0.05);
        font-weight: 800;
      }
    }
  }
}

.header-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24rpx;
  
  .stat-card {
    background-color: #fff;
    border-radius: 24rpx;
    padding: 24rpx;
    display: flex;
    flex-direction: column;
    align-items: center;
    box-shadow: 0 4rpx 12rpx rgba(0, 0, 0, 0.02);
    
    .stat-value {
      font-size: 36rpx;
      font-weight: 700;
      color: #1C1C1E;
    }
    
    .stat-label {
      font-size: 24rpx;
      color: #8E8E93;
      margin-top: 4rpx;
      font-weight: 500;
    }
  }
}

.loading-state {
  padding: 32rpx;
}

.empty-wrap {
  padding: 100rpx 40rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  
  .empty-tip {
    font-size: 26rpx;
    color: #AEAEB2;
    margin-top: 20rpx;
  }
}

.card-list {
  padding: 0 32rpx 32rpx;
}

.battery-card {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 32rpx;
  margin-bottom: 32rpx;
  box-shadow: 0 4rpx 20rpx rgba(0, 0, 0, 0.03);
  position: relative;
  overflow: hidden;
  transition: all 0.2s ease;
  
  &.card-hover {
    transform: scale(0.98);
    background-color: #FAFAFA;
  }
}

.offline-tag {
  position: absolute;
  top: 0;
  right: 0;
  background-color: #F2F2F7;
  padding: 8rpx 20rpx;
  border-bottom-left-radius: 20rpx;
  display: flex;
  align-items: center;
  gap: 6rpx;
  
  .offline-icon-text {
    font-size: 20rpx;
    color: #8E8E93;
    font-weight: bold;
  }

  text {
    font-size: 22rpx;
    color: #8E8E93;
    font-weight: 500;
  }
}

.card-header {
  display: flex;
  align-items: center;
  margin-bottom: 32rpx;
  
  .health-badge {
    width: 100rpx;
    height: 100rpx;
    border-radius: 24rpx;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    margin-right: 24rpx;
    
    .score {
      font-size: 34rpx;
      font-weight: 700;
      line-height: 1;
    }
    
    .label {
      font-size: 18rpx;
      color: #8E8E93;
      margin-top: 4rpx;
      font-weight: 600;
    }
  }
  
  .header-info {
    flex: 1;
    
    .name-row {
      display: flex;
      align-items: center;
      gap: 12rpx;
      margin-bottom: 8rpx;
      
      .battery-name {
        font-size: 32rpx;
        font-weight: 600;
        color: #1C1C1E;
      }
    }
    
    .device-row {
      display: flex;
      align-items: center;
      gap: 8rpx;
      
      .device-icon-text {
        font-size: 20rpx;
        color: #AEAEB2;
        font-weight: bold;
      }
      
      .device-id {
        font-size: 24rpx;
        color: #AEAEB2;
      }
    }
  }

  .arrow-icon-text {
    font-size: 24rpx;
    color: #C7C7CC;
    font-weight: 400;
  }
}

.card-meta {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  background-color: #F2F2F7;
  border-radius: 24rpx;
  padding: 20rpx;
  margin-bottom: 32rpx;
  
  .meta-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    
    .meta-label {
      font-size: 20rpx;
      color: #8E8E93;
      margin-bottom: 4rpx;
    }
    
    .meta-value {
      font-size: 24rpx;
      color: #1C1C1E;
      font-weight: 600;
    }
  }
}

.dimension-section {
  border-top: 1rpx solid #F2F2F7;
  padding-top: 24rpx;
}

.dim-row {
  display: flex;
  align-items: center;
  margin-bottom: 16rpx;
  
  &:last-child {
    margin-bottom: 0;
  }
  
  .dim-label {
    font-size: 22rpx;
    color: #8E8E93;
    width: 60rpx;
  }
  
  .dim-bar-bg {
    flex: 1;
    height: 8rpx;
    background-color: #F2F2F7;
    border-radius: 4rpx;
    margin: 0 16rpx;
    overflow: hidden;
    
    .dim-bar-fill {
      height: 100%;
      border-radius: 4rpx;
      transition: width 0.6s ease-out;
    }
  }
  
  .dim-score {
    font-size: 22rpx;
    color: #1C1C1E;
    font-weight: 600;
    width: 40rpx;
    text-align: right;
  }
}

.safe-area-inset-bottom {
  height: calc(env(safe-area-inset-bottom) + 40rpx);
}
</style>
