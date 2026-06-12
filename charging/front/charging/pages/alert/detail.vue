<template>
  <view class="container">
    <!-- 自定义导航栏 -->
    <uv-navbar 
      title="预警详情" 
      :fixed="true" 
      :placeholder="false"
      bg-color="transparent"
      title-style="font-weight: bold; color: #fff;"
      left-icon-color="#fff"
      @leftClick="goBack"
    />

    <view v-if="loading" class="skeleton-wrap">
      <uv-skeleton :loading="true" :rows="10" border-radius="24rpx" />
    </view>

    <view v-else-if="detail" class="detail-content">
      <!-- 顶部状态横幅 (大圆角背景) -->
      <view class="header-banner" :style="{ background: headerGradient }">
        <view class="status-icon-box">
          <uv-icon class="status-icon-text" :name="statusIconName" color="#fff" :size="34" />
        </view>
        <text class="alert-title">{{ typeLabel(detail.type) }}</text>
        <view class="level-badge-row">
          <view class="level-badge">
            <text class="badge-text">{{ levelLabel(detail.level) }}</text>
          </view>
          <view class="read-status" v-if="!detail.is_read">
            <view class="dot"></view>
            <text>未处理</text>
          </view>
          <text class="read-status processed" v-else>已读</text>
        </view>
      </view>

      <view class="cards-section">
        <!-- 核心数值卡片 -->
        <view class="value-card" v-if="detail.trigger_value != null">
          <view class="value-item trigger">
            <text class="v-label">触发数值</text>
            <view class="v-content">
              <text class="v-num" :style="{ color: levelColor(detail.level) }">{{ detail.trigger_value }}</text>
              <text class="v-unit">{{ detail.unit || '' }}</text>
            </view>
          </view>
          <view class="v-divider"></view>
          <view class="value-item threshold">
            <text class="v-label">安全阈值</text>
            <view class="v-content">
              <text class="v-num safe">{{ detail.threshold }}</text>
              <text class="v-unit">{{ detail.unit || '' }}</text>
            </view>
          </view>
        </view>

        <!-- 详细信息列表 -->
        <view class="info-group">
          <view class="info-item">
            <view class="i-left">
              <uv-icon class="i-icon-text" name="tags" color="#8E8E93" :size="18" />
              <text class="i-label">预警类型</text>
            </view>
            <text class="i-value">{{ typeLabel(detail.type) }}</text>
          </view>
          <view class="h-divider"></view>
          <view class="info-item">
            <view class="i-left">
              <uv-icon class="i-icon-text" name="grid" color="#8E8E93" :size="18" />
              <text class="i-label">设备名称</text>
            </view>
            <text class="i-value">{{ detail.device_name || '未知设备' }}</text>
          </view>
          <view class="h-divider"></view>
          <view class="info-item">
            <view class="i-left">
              <uv-icon class="i-icon-text" name="clock" color="#8E8E93" :size="18" />
              <text class="i-label">触发时间</text>
            </view>
            <text class="i-value">{{ formatTime(detail.created_at) }}</text>
          </view>
          <view class="h-divider"></view>
          <view class="info-item">
            <view class="i-left">
              <uv-icon class="i-icon-text" name="info-circle" color="#8E8E93" :size="18" />
              <text class="i-label">当前状态</text>
            </view>
            <uv-tags 
              :text="detail.is_read ? '已读' : '待处理'" 
              :type="detail.is_read ? 'info' : 'error'" 
              size="mini"
              shape="circle"
              :plain="detail.is_read"
            />
          </view>
        </view>

        <!-- 预警描述 -->
        <view class="desc-card" v-if="detail.description">
          <view class="desc-header">
            <uv-icon class="desc-icon-text" name="file-text" color="#007AFF" :size="18" />
            <text class="desc-title">预警详情说明</text>
          </view>
          <text class="desc-content">{{ detail.description }}</text>
        </view>

        <!-- 建议操作 -->
        <view class="action-card">
          <view class="action-header">
            <uv-icon class="action-icon-text" name="setting" color="#1C1C1E" :size="18" />
            <text class="action-title">系统处理动作</text>
          </view>
          <view class="action-box">
            <view class="action-dot"></view>
            <text class="action-text">{{ detail.action || '已向车主推送实时预警通知，并记录至系统日志。' }}</text>
          </view>
        </view>
      </view>

      <!-- 底部按钮 -->
      <view class="footer-actions">
        <uv-button 
          text="我知道了" 
          color="linear-gradient(to right, #1C1C1E, #3A3A3C)"
          shape="circle" 
          custom-style="height: 100rpx; font-weight: 600;"
          @click="goBack"
        />
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { getAlertDetail } from '@/api/alert'
import { ALERT_TYPE_LABEL, ALERT_LEVEL_COLOR } from '@/utils/constants'

const id = ref('')
const detail = ref(null)
const loading = ref(false)

const headerGradient = computed(() => {
  if (!detail.value) return 'linear-gradient(135deg, #8E8E93, #636366)'
  const color = levelColor(detail.value.level)
  return `linear-gradient(135deg, ${color}, ${darkenColor(color)})`
})

const statusIconName = computed(() => {
  if (!detail.value) return 'warning-fill'
  const icons = {
    high: 'warning-fill',
    medium: 'info-circle',
    low: 'checkmark-circle-fill'
  }
  return icons[detail.value.level] || 'warning-fill'
})

const typeLabel = (t) => ALERT_TYPE_LABEL[t] || t
const levelColor = (l) => ALERT_LEVEL_COLOR[l] || '#8E8E93'
const levelLabel = (l) => ({ high: '高危预警', medium: '中危预警', low: '低危预警' }[l] || l)

const darkenColor = (color) => {
  // 简单的颜色加深逻辑，实际可以使用更复杂的算法
  if (color === '#FF3B30') return '#C42B24' // High
  if (color === '#FF9500') return '#C67100' // Medium
  if (color === '#007AFF') return '#0056B3' // Low
  return '#3A3A3C'
}

const formatTime = (ts) => {
  if (!ts) return '--'
  // 兼容秒级时间戳、毫秒级时间戳和 ISO 字符串
  let d
  if (typeof ts === 'number') {
    d = new Date(ts > 1e12 ? ts : ts * 1000)  // 大于1e12说明已是毫秒
  } else {
    d = new Date(ts)
  }
  if (isNaN(d.getTime())) return '--'
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}`
}

const goBack = () => uni.navigateBack()

const loadDetail = async () => {
  loading.value = true
  try {
    detail.value = await getAlertDetail(id.value)
  } catch (e) {
    uni.showToast({ title: '加载失败', icon: 'none' })
  } finally {
    loading.value = false
  }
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
  display: flex;
  flex-direction: column;
}

.skeleton-wrap {
  padding: 100rpx 40rpx;
  background-color: #fff;
  border-bottom-left-radius: 60rpx;
  border-bottom-right-radius: 60rpx;
}

.header-banner {
  padding: 180rpx 40rpx 60rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  border-bottom-left-radius: 60rpx;
  border-bottom-right-radius: 60rpx;
  box-shadow: 0 10rpx 30rpx rgba(0,0,0,0.1);

  .status-icon-box {
    width: 120rpx;
    height: 120rpx;
    background-color: rgba(255,255,255,0.2);
    border-radius: 40rpx;
    display: flex;
    align-items: center;
    justify-content: center;
    backdrop-filter: blur(10px);
    margin-bottom: 30rpx;
    border: 1rpx solid rgba(255,255,255,0.3);

    .status-icon-text {
      font-size: 56rpx;
      color: #fff;
      font-weight: 800;
    }
  }

  .alert-title {
    font-size: 48rpx;
    font-weight: 800;
    color: #fff;
    margin-bottom: 16rpx;
  }

  .level-badge-row {
    display: flex;
    align-items: center;
    gap: 20rpx;

    .level-badge {
      background-color: rgba(255,255,255,0.25);
      padding: 6rpx 24rpx;
      border-radius: 100rpx;
      backdrop-filter: blur(5px);

      .badge-text {
        font-size: 26rpx;
        font-weight: 600;
        color: #fff;
      }
    }

    .read-status {
      display: flex;
      align-items: center;
      gap: 8rpx;
      font-size: 26rpx;
      color: rgba(255,255,255,0.8);

      .dot {
        width: 12rpx;
        height: 12rpx;
        background-color: #fff;
        border-radius: 50%;
        box-shadow: 0 0 10rpx #fff;
      }

      &.processed {
        opacity: 0.6;
      }
    }
  }
}

.cards-section {
  flex: 1;
  padding: 40rpx;
  display: flex;
  flex-direction: column;
  gap: 30rpx;
  margin-top: -30rpx;
}

.value-card {
  background-color: #fff;
  border-radius: 30rpx;
  padding: 40rpx;
  display: flex;
  align-items: center;
  box-shadow: 0 4rpx 20rpx rgba(0,0,0,0.03);

  .value-item {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12rpx;

    .v-label {
      font-size: 26rpx;
      color: #8E8E93;
      font-weight: 500;
    }

    .v-content {
      display: flex;
      align-items: baseline;
      gap: 4rpx;

      .v-num {
        font-size: 64rpx;
        font-weight: 800;
        line-height: 1;

        &.safe {
          color: #34C759;
        }
      }

      .v-unit {
        font-size: 26rpx;
        color: #AEAEB2;
        font-weight: 600;
      }
    }
  }

  .v-divider {
    width: 2rpx;
    height: 80rpx;
    background-color: #F2F2F7;
    margin: 0 20rpx;
  }
}

.info-group {
  background-color: #fff;
  border-radius: 30rpx;
  overflow: hidden;
  box-shadow: 0 4rpx 20rpx rgba(0,0,0,0.02);

  .info-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 30rpx;

    .i-left {
      display: flex;
      align-items: center;
      gap: 16rpx;

      .i-icon-text {
        font-size: 24rpx;
        color: #8E8E93;
        font-weight: bold;
        width: 36rpx;
        text-align: center;
      }

      .i-label {
        font-size: 30rpx;
        color: #8E8E93;
        font-weight: 500;
      }
    }

    .i-value {
      font-size: 30rpx;
      color: #1C1C1E;
      font-weight: 600;

      &.mono {
        font-family: monospace;
        color: #48484A;
      }
    }
  }

  .h-divider {
    height: 1rpx;
    background-color: #F2F2F7;
    margin: 0 30rpx;
  }
}

.desc-card, .action-card {
  background-color: #fff;
  border-radius: 30rpx;
  padding: 30rpx;
  box-shadow: 0 4rpx 20rpx rgba(0,0,0,0.02);
  display: flex;
  flex-direction: column;
  gap: 20rpx;

  .desc-header, .action-header {
    display: flex;
    align-items: center;
    gap: 12rpx;

    .desc-icon-text, .action-icon-text {
      font-size: 24rpx;
      color: #1C1C1E;
      font-weight: bold;
      width: 36rpx;
      text-align: center;
    }

    .desc-title, .action-title {
      font-size: 32rpx;
      font-weight: 700;
      color: #1C1C1E;
    }
  }

  .desc-content {
    font-size: 30rpx;
    color: #48484A;
    line-height: 1.6;
    background-color: #F9F9FB;
    padding: 24rpx;
    border-radius: 20rpx;
  }

  .action-box {
    display: flex;
    gap: 16rpx;
    background-color: #F2F2F7;
    padding: 24rpx;
    border-radius: 20rpx;

    .action-dot {
      width: 12rpx;
      height: 12rpx;
      background-color: #8E8E93;
      border-radius: 50%;
      margin-top: 14rpx;
      flex-shrink: 0;
    }

    .action-text {
      font-size: 28rpx;
      color: #8E8E93;
      line-height: 1.5;
    }
  }
}

.footer-actions {
  padding: 40rpx;
  padding-bottom: calc(40rpx + env(safe-area-inset-bottom));
}
</style>
