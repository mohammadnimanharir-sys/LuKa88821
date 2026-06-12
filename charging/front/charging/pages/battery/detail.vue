<template>
  <view class="container">
    <uv-navbar 
      title="电池详情" 
      :fixed="true" 
      :placeholder="true"
      bg-color="transparent"
      :title-style="{ fontWeight: 'bold', color: '#fff' }"
      left-icon-color="#fff"
      autoBack
    />

    <view v-if="loading && !detail" class="loading-state">
      <uv-skeleton :loading="true" :rows="10" border-radius="24rpx" />
    </view>

    <scroll-view v-else-if="detail" scroll-y class="scroll-content">
      <!-- 英雄背景 -->
      <view class="hero-bg" :style="{ background: healthGradient(detail.health_score) }">
        <view class="glow-orb"></view>
        
        <view class="score-section">
          <view class="score-visual">
            <view class="score-circle-outer">
              <view class="score-circle-inner">
                <text class="score-num">{{ detail.health_score }}</text>
                <text class="score-unit">SOH</text>
              </view>
            </view>
          </view>
          
          <view class="score-text">
            <text class="health-status">{{ healthDesc(detail.health_score) }}</text>
            <view class="battery-name-row">
              <uv-icon class="info-icon-text" name="info-circle-fill" color="rgba(255,255,255,0.9)" :size="14" />
              <text class="battery-name">{{ detail.battery_name || `电池 #${detail.id}` }}</text>
            </view>
          </view>
        </view>
      </view>

      <view class="content-body">
        <!-- 建议更换提醒 -->
        <view v-if="detail.need_replace" class="warning-banner">
          <uv-icon class="warning-icon-text" name="warning-fill" color="#FF9500" :size="18" />
          <text class="warning-text">检测到电池严重老化，为了您的用电安全，建议尽快联系售后更换电池。</text>
        </view>

        <!-- 评分维度 -->
        <view class="info-section">
          <view class="section-header">
            <text class="section-title">评分维度</text>
            <text class="section-desc">基于历史大数据算法评估</text>
          </view>
          
          <view class="dimension-card">
            <view class="dim-item" v-for="dim in dimensions" :key="dim.key">
              <view class="dim-info">
                <text class="dim-label">{{ dim.label }}</text>
                <text class="dim-value" :style="{ color: dim.color }">{{ detail[dim.key] || 0 }}</text>
              </view>
              <view class="dim-progress-bg">
                <view 
                  class="dim-progress-fill" 
                  :style="{ 
                    width: (detail[dim.key] || 0) + '%', 
                    backgroundColor: dim.color,
                    boxShadow: `0 4rpx 12rpx ${dim.color}40`
                  }"
                ></view>
              </view>
            </view>
          </view>
        </view>

        <!-- 使用统计 -->
        <view class="info-section">
          <view class="section-header">
            <text class="section-title">使用统计</text>
          </view>
          
          <view class="stats-grid">
            <view class="stat-card">
              <view class="stat-icon" style="background-color: rgba(0, 122, 255, 0.1);">
                <uv-icon class="stat-icon-text" name="reload" color="#007AFF" :size="20" />
              </view>
              <text class="stat-value">{{ detail.charge_count }}</text>
              <text class="stat-label">充电次数</text>
            </view>
            
            <view class="stat-card">
              <view class="stat-icon" style="background-color: rgba(52, 199, 89, 0.1);">
                <uv-icon class="stat-icon-text" name="clock" color="#34C759" :size="20" />
              </view>
              <text class="stat-value">{{ formatHours(detail.total_duration) }}</text>
              <text class="stat-label">总时长</text>
            </view>
            
            <view class="stat-card">
              <view class="stat-icon" style="background-color: rgba(255, 149, 0, 0.1);">
                <uv-icon class="stat-icon-text" name="level" color="#FF9500" :size="20" />
              </view>
              <text class="stat-value">{{ detail.avg_resistance }}</text>
              <text class="stat-label">平均内阻(mΩ)</text>
            </view>
            
            <view class="stat-card">
              <view class="stat-icon" style="background-color: rgba(255, 59, 48, 0.1);">
                <uv-icon class="stat-icon-text" name="warning-fill" color="#FF3B30" :size="20" />
              </view>
              <text class="stat-value">{{ detail.alert_count }}</text>
              <text class="stat-label">预警次数</text>
            </view>
          </view>
        </view>

        <!-- 基本属性 -->
        <view class="info-section">
          <view class="section-header">
            <text class="section-title">基本属性</text>
          </view>
          <view class="attr-list-card">
            <view class="attr-item">
              <text class="attr-label">品牌</text>
              <text class="attr-value">{{ detail.brand || '通用型' }}</text>
            </view>
            <view class="attr-item">
              <text class="attr-label">容量</text>
              <text class="attr-value">{{ detail.capacity ? detail.capacity + ' Ah' : '--' }}</text>
            </view>
            <view class="attr-item">
              <text class="attr-label">绑定设备</text>
              <text class="attr-value">{{ detail.device_id }}</text>
            </view>
            <view class="attr-item no-border">
              <text class="attr-label">最后评估</text>
              <text class="attr-value">{{ formatTime(detail.last_scored_at) }}</text>
            </view>
          </view>
        </view>
      </view>
      
      <view class="safe-area-inset-bottom"></view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { getBatteryDetail, getBatteryHealth } from '@/api/battery'

const id = ref('')
const detail = ref(null)
const loading = ref(false)

const dimensions = [
  { key: 'resistance_score', label: '内阻评分 (40%)', color: '#007AFF' },
  { key: 'temp_score',       label: '温升评分 (30%)', color: '#34C759' },
  { key: 'cycle_score',      label: '循环评分 (20%)', color: '#FF9500' },
  { key: 'alert_score',      label: '预警评分 (10%)', color: '#FF3B30' }
]

const loadDetail = async () => {
  loading.value = true
  try {
    const [info, health] = await Promise.all([
      getBatteryDetail(id.value),
      getBatteryHealth(id.value)
    ])
    detail.value = { ...info, ...health }
  } catch (e) {
    uni.showToast({ title: '加载失败', icon: 'none' })
  } finally {
    loading.value = false
  }
}

const healthGradient = (s) => {
  if (s >= 80) return 'linear-gradient(135deg, #34C759 0%, #30B753 100%)'
  if (s >= 60) return 'linear-gradient(135deg, #FF9500 0%, #FF8E00 100%)'
  return 'linear-gradient(135deg, #FF3B30 0%, #E0352B 100%)'
}

const healthDesc = (s) => {
  if (s >= 80) return '电池状态良好'
  if (s >= 60) return '电池轻度老化'
  if (s >= 40) return '电池中度老化'
  return '电池严重老化'
}

const formatHours = (s) => {
  if (!s) return '0h'
  return `${Math.floor(s / 3600)}h`
}

const formatTime = (ts) => {
  if (!ts) return '--'
  const d = new Date(ts)
  return `${d.getFullYear()}/${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

onLoad((options) => {
  id.value = options.id
  loadDetail()
})
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
}

.loading-state {
  padding: 32rpx;
}

.scroll-content {
  height: 100vh;
}

.hero-bg {
  height: 520rpx;
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: flex-end;
  padding: 0 40rpx 60rpx;
  
  .glow-orb {
    position: absolute;
    width: 400rpx;
    height: 400rpx;
    background: radial-gradient(circle, rgba(255,255,255,0.3) 0%, rgba(255,255,255,0) 70%);
    top: -100rpx;
    right: -100rpx;
    pointer-events: none;
  }
}

.score-section {
  display: flex;
  align-items: center;
  z-index: 1;
  width: 100%;
}

.score-visual {
  margin-right: 40rpx;
  
  .score-circle-outer {
    width: 180rpx;
    height: 180rpx;
    border-radius: 50%;
    background: rgba(255, 255, 255, 0.2);
    display: flex;
    align-items: center;
    justify-content: center;
    backdrop-filter: blur(10px);
  }
  
  .score-circle-inner {
    width: 140rpx;
    height: 140rpx;
    border-radius: 50%;
    background: #fff;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    box-shadow: 0 8rpx 24rpx rgba(0, 0, 0, 0.1);
    
    .score-num {
      font-size: 52rpx;
      font-weight: 800;
      color: #1C1C1E;
      line-height: 1;
    }
    
    .score-unit {
      font-size: 20rpx;
      color: #8E8E93;
      margin-top: 4rpx;
      font-weight: 600;
    }
  }
}

.score-text {
  flex: 1;
  
  .health-status {
    font-size: 44rpx;
    font-weight: bold;
    color: #fff;
    display: block;
    margin-bottom: 12rpx;
  }
  
  .battery-name-row {
    display: flex;
    align-items: center;
    
    .info-icon-text {
      font-size: 24rpx;
      color: rgba(255, 255, 255, 0.7);
      margin-right: 8rpx;
    }

    .battery-name {
      font-size: 26rpx;
      color: rgba(255, 255, 255, 0.8);
    }
  }
}

.content-body {
  margin-top: -30rpx;
  background-color: #F2F2F7;
  border-radius: 40rpx 40rpx 0 0;
  padding: 40rpx 32rpx;
  position: relative;
  z-index: 2;
}

.warning-banner {
  background-color: rgba(255, 59, 48, 0.08);
  border-radius: 24rpx;
  padding: 24rpx;
  display: flex;
  align-items: flex-start;
  margin-bottom: 40rpx;
  
  .warning-icon-text {
    font-size: 32rpx;
    color: #FF3B30;
    margin-right: 16rpx;
    font-weight: bold;
    line-height: 1.2;
  }

  .warning-text {
    flex: 1;
    font-size: 26rpx;
    color: #FF3B30;
    line-height: 1.5;
    font-weight: 500;
  }
}

.info-section {
  margin-bottom: 48rpx;
  
  .section-header {
    margin-bottom: 24rpx;
    padding-left: 8rpx;
    
    .section-title {
      font-size: 34rpx;
      font-weight: bold;
      color: #1C1C1E;
    }
    
    .section-desc {
      font-size: 26rpx;
      color: #8E8E93;
      margin-left: 16rpx;
    }
  }
}

.dimension-card {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 32rpx;
  box-shadow: 0 4rpx 20rpx rgba(0, 0, 0, 0.03);
}

.dim-item {
  margin-bottom: 32rpx;
  
  &:last-child {
    margin-bottom: 0;
  }
  
  .dim-info {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12rpx;
    
    .dim-label {
      font-size: 28rpx;
      color: #3A3A3C;
      font-weight: 500;
    }
    
    .dim-value {
      font-size: 30rpx;
      font-weight: 700;
    }
  }
  
  .dim-progress-bg {
    height: 12rpx;
    background-color: #F2F2F7;
    border-radius: 6rpx;
    overflow: hidden;
    
    .dim-progress-fill {
      height: 100%;
      border-radius: 6rpx;
      transition: width 0.6s ease-out;
    }
  }
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 24rpx;
}

.stat-card {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 32rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  box-shadow: 0 4rpx 20rpx rgba(0, 0, 0, 0.03);
  
  .stat-icon {
    width: 80rpx;
    height: 80rpx;
    border-radius: 24rpx;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 20rpx;
    
    .stat-icon-text {
      font-size: 32rpx;
      font-weight: bold;
    }
  }
  
  .stat-value {
    font-size: 36rpx;
    font-weight: 700;
    color: #1C1C1E;
    margin-bottom: 4rpx;
  }
  
  .stat-label {
    font-size: 24rpx;
    color: #8E8E93;
    font-weight: 500;
  }
}

.attr-list-card {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 0 32rpx;
  box-shadow: 0 4rpx 20rpx rgba(0, 0, 0, 0.03);
}

.attr-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 32rpx 0;
  border-bottom: 1rpx solid #F2F2F7;
  
  &.no-border {
    border-bottom: none;
  }
  
  .attr-label {
    font-size: 28rpx;
    color: #8E8E93;
  }
  
  .attr-value {
    font-size: 28rpx;
    color: #1C1C1E;
    font-weight: 500;
  }
}

.safe-area-inset-bottom {
  height: calc(env(safe-area-inset-bottom) + 40rpx);
}
</style>
