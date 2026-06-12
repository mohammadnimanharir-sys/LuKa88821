<template>
  <view class="container">
    <uv-navbar 
      title="电池档案" 
      :fixed="true" 
      :placeholder="true"
      bg-color="#F7F7F7"
      :title-style="{ fontWeight: 'bold', color: '#1C1C1E' }"
    />

    <view class="header-section">
      <text class="title">电池列表</text>
      <text class="subtitle">共 {{ batteries.length }} 块电池</text>
    </view>

    <view v-if="loading && batteries.length === 0" class="loading-state">
      <uv-skeleton :loading="true" :rows="5" border-radius="24rpx" />
    </view>

    <view v-else-if="batteries.length === 0" class="empty-wrap">
      <uv-empty mode="data" text="暂无电池档案" icon="https://cdn.uviewui.com/uview/empty/data.png" />
    </view>

    <scroll-view v-else scroll-y class="scroll-content" refresher-enabled :refresher-triggered="refreshing" @refresherrefresh="onRefresh">
      <view class="list-container">
        <view
          v-for="bat in batteries"
          :key="bat.id"
          class="battery-card"
          hover-class="card-hover"
          @click="goDetail(bat.id)"
        >
          <view class="card-left">
            <view class="health-badge" :style="{ backgroundColor: healthColor(bat.health_score, true) }">
              <text class="score" :style="{ color: healthColor(bat.health_score) }">{{ bat.health_score ?? '--' }}</text>
              <text class="label">SOH</text>
            </view>
          </view>

          <view class="card-body">
            <view class="name-row">
              <text class="battery-name">{{ bat.battery_name || `电池 #${bat.id}` }}</text>
              <uv-tags
                v-if="bat.need_replace"
                text="建议更换"
                type="error"
                size="mini"
                shape="circle"
                :custom-style="{ marginLeft: '12rpx' }"
              />
            </view>
            
            <view class="meta-grid">
              <view class="meta-item">
                <uv-icon class="meta-icon-text" name="reload" color="#AEAEB2" :size="16" />
                <text class="meta-text">{{ bat.charge_count }} 次循环</text>
              </view>
              <view class="meta-item">
                <uv-icon class="meta-icon-text" name="level" color="#AEAEB2" :size="16" />
                <text class="meta-text">{{ bat.avg_resistance }} mΩ</text>
              </view>
            </view>
            
            <view class="device-info">
              <uv-icon class="device-icon-text" name="grid" color="#AEAEB2" :size="16" />
              <text class="device-text">设备 ID: {{ bat.device_id }}</text>
            </view>
          </view>

          <view class="card-right">
            <uv-icon class="arrow-icon-text" name="arrow-right" color="#C7C7CC" :size="18" />
          </view>
        </view>
      </view>
      <view class="safe-area-inset-bottom"></view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow, onPullDownRefresh } from '@dcloudio/uni-app'
import { getBatteries } from '@/api/battery'

const batteries = ref([])
const loading = ref(false)
const refreshing = ref(false)

const loadBatteries = async () => {
  if (!refreshing.value) loading.value = true
  try {
    const res = await getBatteries()
    batteries.value = res || []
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
  background-color: #F7F7F7;
  display: flex;
  flex-direction: column;
}

.header-section {
  padding: 40rpx 32rpx 20rpx;
  
  .title {
    font-size: 48rpx;
    font-weight: bold;
    color: #1C1C1E;
    display: block;
  }
  
  .subtitle {
    font-size: 26rpx;
    color: #8E8E93;
    margin-top: 8rpx;
    display: block;
  }
}

.loading-state {
  padding: 32rpx;
}

.empty-wrap {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding-bottom: 200rpx;
}

.scroll-content {
  flex: 1;
  overflow: hidden;
}

.list-container {
  padding: 12rpx 32rpx 32rpx;
}

.battery-card {
  display: flex;
  align-items: center;
  background-color: #FFFFFF;
  border-radius: 32rpx;
  padding: 32rpx;
  margin-bottom: 24rpx;
  box-shadow: 0 4rpx 20rpx rgba(0, 0, 0, 0.03);
  transition: all 0.2s ease;
  
  &.card-hover {
    transform: scale(0.98);
    background-color: #FAFAFA;
  }
  
  .card-left {
    margin-right: 32rpx;
    
    .health-badge {
      width: 110rpx;
      height: 110rpx;
      border-radius: 28rpx;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      
      .score {
        font-size: 36rpx;
        font-weight: 700;
        line-height: 1;
      }
      
      .label {
        font-size: 20rpx;
        color: #8E8E93;
        margin-top: 6rpx;
        font-weight: 600;
      }
    }
  }
  
  .card-body {
    flex: 1;
    
    .name-row {
      display: flex;
      align-items: center;
      margin-bottom: 12rpx;
      
      .battery-name {
        font-size: 32rpx;
        font-weight: 600;
        color: #1C1C1E;
      }
    }
    
    .meta-grid {
      display: flex;
      flex-wrap: wrap;
      margin-bottom: 8rpx;
      
      .meta-item {
      display: flex;
      align-items: center;
      margin-right: 24rpx;

      .meta-icon-text {
        font-size: 20rpx;
        color: #8E8E93;
        font-weight: bold;
        margin-right: 8rpx;
      }
      
      .meta-text {
        font-size: 26rpx;
        color: #8E8E93;
      }
    }
  }
  
  .device-info {
    display: flex;
    align-items: center;

    .device-icon-text {
      font-size: 20rpx;
      color: #AEAEB2;
      font-weight: bold;
      margin-right: 8rpx;
    }
    
    .device-text {
      font-size: 24rpx;
      color: #AEAEB2;
    }
  }
  }
  
  .card-right {
    padding-left: 20rpx;

    .arrow-icon-text {
      font-size: 24rpx;
      color: #C7C7CC;
      font-weight: 400;
    }
  }
}

.safe-area-inset-bottom {
  height: env(safe-area-inset-bottom);
}
</style>
