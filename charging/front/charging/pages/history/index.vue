<template>
  <view class="container">
    <!-- 自定义导航栏 -->
    <uv-navbar 
      title="充电历史" 
      :fixed="true" 
      :placeholder="true"
      bg-color="#F2F2F7"
      title-style="font-weight: bold; color: #1C1C1E;"
      left-icon=""
    />

    <!-- 顶部统计概览 -->
    <view class="summary-section" v-if="records.length > 0">
      <view class="summary-card">
        <view class="sum-item">
          <text class="sum-value">{{ totalKwh }}</text>
          <text class="sum-label">累计电量 (kWh)</text>
        </view>
        <view class="sum-divider"></view>
        <view class="sum-item">
          <text class="sum-value">{{ totalCount }}</text>
          <text class="sum-label">充电次数</text>
        </view>
      </view>
    </view>

    <!-- 筛选面板 -->
    <view class="filter-panel">
      <view class="date-selector">
        <view class="date-input" @click="showStartPicker = true">
          <uv-icon class="date-icon-text" name="calendar" color="#8E8E93" :size="18" />
          <text :class="{ placeholder: !startDate }">{{ startDate || '开始日期' }}</text>
        </view>
        <view class="date-arrow">
          <uv-icon class="arrow-icon-text" name="arrow-right" color="#C7C7CC" :size="16" />
        </view>
        <view class="date-input" @click="showEndPicker = true">
          <uv-icon class="date-icon-text" name="calendar" color="#8E8E93" :size="18" />
          <text :class="{ placeholder: !endDate }">{{ endDate || '结束日期' }}</text>
        </view>
        <view class="search-btn" @click="loadRecords(true)">
          <uv-icon class="search-icon-text" name="search" color="#fff" :size="20" :bold="true" />
        </view>
      </view>
    </view>

    <!-- 列表内容 -->
    <view class="list-section">
      <view v-if="loading && records.length === 0" class="skeleton-wrap">
        <uv-skeleton :loading="true" :rows="8" border-radius="24rpx" />
      </view>

      <view v-else-if="records.length === 0" class="empty-wrap">
        <uv-empty mode="history" text="暂无充电历史记录" icon="https://cdn.uviewui.com/uview/empty/history.png" />
      </view>

      <view v-else class="record-list">
        <view
          v-for="item in records"
          :key="item.id"
          class="record-card"
          @click="goDetail(item.id)"
        >
          <view class="card-left">
            <view class="energy-box">
              <text class="energy-val">{{ item.energy_kwh }}</text>
              <text class="energy-unit">kWh</text>
            </view>
          </view>
          
          <view class="card-right">
            <view class="card-header">
              <text class="record-time">{{ formatDateTime(item.start_time) }}</text>
              <uv-icon class="arrow-icon-text" name="arrow-right" color="#C7C7CC" :size="18" />
            </view>
            
            <view class="meta-grid">
              <view class="meta-item">
                <uv-icon class="meta-icon-text" name="clock" color="#AEAEB2" :size="16" />
                <text>{{ formatDuration(item.duration) }}</text>
              </view>
              <view class="meta-item">
                <uv-icon class="meta-icon-text" name="integral" color="#AEAEB2" :size="16" />
                <text>{{ item.avg_power }}W</text>
              </view>
              <view class="meta-item">
                <uv-icon class="meta-icon-text" name="arrow-up-fill" color="#AEAEB2" :size="16" />
                <text>{{ item.max_temperature }}℃</text>
              </view>
            </view>
          </view>
        </view>

        <!-- 上拉加载 -->
        <view class="load-status">
          <uv-load-more :status="loadMoreStatus" @loadmore="loadRecords(false)" />
        </view>
      </view>
    </view>

    <!-- 日期选择弹窗 -->
    <uv-datetime-picker
      v-model="startPickerVal"
      mode="date"
      :show="showStartPicker"
      @confirm="onStartConfirm"
      @cancel="showStartPicker = false"
      confirm-color="#007AFF"
    />
    <uv-datetime-picker
      v-model="endPickerVal"
      mode="date"
      :show="showEndPicker"
      @confirm="onEndConfirm"
      @cancel="showEndPicker = false"
      confirm-color="#007AFF"
    />
  </view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { onLoad, onPullDownRefresh, onReachBottom } from '@dcloudio/uni-app'
import { getChargingRecords } from '@/api/charging'

const records = ref([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)
const loadMoreStatus = ref('loadmore')
const deviceId = ref('')
const startDate = ref('')
const endDate = ref('')
const _todayMidnightMs = () => { const d = new Date(); d.setHours(0,0,0,0); return d.getTime(); }
const startPickerVal = ref(_todayMidnightMs())
const endPickerVal = ref(_todayMidnightMs())
const showStartPicker = ref(false)
const showEndPicker = ref(false)

const totalKwh = computed(() => {
  const sum = records.value.reduce((acc, cur) => acc + Number(cur.energy_kwh || 0), 0)
  return sum.toFixed(2)
})

const totalCount = computed(() => total.value || records.value.length)

const loadRecords = async (reset = false) => {
  if (reset) {
    page.value = 1
    records.value = []
    loadMoreStatus.value = 'loadmore'
  }
  
  if (loadMoreStatus.value === 'nomore' && !reset) return
  
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
      device_id: deviceId.value || undefined,
      start_date: startDate.value || undefined,
      end_date: endDate.value || undefined
    }
    const res = await getChargingRecords(params)
    const items = res.items || []
    records.value = reset ? items : [...records.value, ...items]
    total.value = res.total ?? items.length
    page.value++
    loadMoreStatus.value = records.value.length >= total.value ? 'nomore' : 'loadmore'
  } catch (e) {
    uni.showToast({ title: '加载失败', icon: 'none' })
  } finally {
    loading.value = false
  }
}

const _fmtDate = (val) => {
  // val 可能是时间戳(ms)、时间戳(s)、Date 对象或 'YYYY-MM-DD' 字符串
  if (!val) return ''
  // 如果已是 YYYY-MM-DD 格式字符串则直接返回
  if (typeof val === 'string' && /^\d{4}-\d{2}-\d{2}/.test(val)) return val.slice(0, 10)
  const d = new Date(typeof val === 'number' && val < 9999999999 ? val * 1000 : val)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

const onStartConfirm = (e) => {
  const raw = e?.value ?? e
  startDate.value = _fmtDate(raw)
  // 不要覆写 startPickerVal — v-model 已将其保持为毫秒时间戳
  showStartPicker.value = false
}

const onEndConfirm = (e) => {
  const raw = e?.value ?? e
  endDate.value = _fmtDate(raw)
  // 不要覆写 endPickerVal — v-model 已将其保持为毫秒时间戳
  showEndPicker.value = false
}

const formatDateTime = (ts) => {
  if (!ts) return ''
  // 兼容秒级时间戳（小于 99999999999 视为秒）
  const ms = typeof ts === 'number' && ts < 99999999999 ? ts * 1000 : ts
  const d = new Date(ms)
  return `${d.getMonth() + 1}月${d.getDate()}日 ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const formatDuration = (s) => {
  if (!s) return '--'
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  return h > 0 ? `${h}h${m}m` : `${m}m`
}

const goDetail = (id) => {
  uni.navigateTo({ url: `/pages/history/detail?id=${id}` })
}

onLoad((options) => {
  deviceId.value = options.device_id || ''
  loadRecords(true)
})

onPullDownRefresh(async () => {
  await loadRecords(true)
  uni.stopPullDownRefresh()
})

onReachBottom(() => {
  if (loadMoreStatus.value === 'loadmore') {
    loadRecords(false)
  }
})
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
  display: flex;
  flex-direction: column;
}

.summary-section {
  padding: 30rpx 40rpx 10rpx;
}

.summary-card {
  background: linear-gradient(135deg, #1C1C1E, #3A3A3C);
  border-radius: 30rpx;
  padding: 40rpx;
  display: flex;
  align-items: center;
  box-shadow: 0 10rpx 30rpx rgba(0,0,0,0.1);

  .sum-item {
      flex: 1;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 12rpx;

      .sum-value {
        font-size: 48rpx;
        font-weight: 700;
        color: #fff;
      }

      .sum-label {
        font-size: 26rpx;
        color: rgba(255,255,255,0.6);
      }
    }

  .sum-divider {
    width: 2rpx;
    height: 60rpx;
    background-color: rgba(255,255,255,0.1);
    margin: 0 20rpx;
  }
}

.filter-panel {
  padding: 20rpx 40rpx;
  position: sticky;
  top: 88rpx;
  z-index: 10;
  background-color: #F2F2F7;
}

.date-selector {
  display: flex;
  align-items: center;
  background-color: #fff;
  border-radius: 100rpx;
  padding: 10rpx 10rpx 10rpx 30rpx;
  box-shadow: 0 4rpx 12rpx rgba(0,0,0,0.02);

  .date-input {
    flex: 1;
    display: flex;
    align-items: center;
    gap: 12rpx;
    
    .date-icon-text {
      font-size: 26rpx;
      color: #8E8E93;
      font-weight: 700;
    }

    text {
      font-size: 26rpx;
      color: #1C1C1E;
      font-weight: 500;
      
      &.placeholder {
        color: #C7C7CC;
      }
    }
  }

  .date-arrow {
    padding: 0 10rpx;

    .arrow-icon-text {
      font-size: 20rpx;
      color: #C7C7CC;
      font-weight: 400;
    }
  }

  .search-btn {
    width: 72rpx;
    height: 72rpx;
    background-color: #007AFF;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-left: 10rpx;
    transition: transform 0.2s;

    .search-icon-text {
      font-size: 28rpx;
      color: #fff;
      font-weight: 700;
    }

    &:active {
      transform: scale(0.9);
    }
  }
}

.list-section {
  flex: 1;
  padding: 0 40rpx 40rpx;
}

.skeleton-wrap {
  background-color: #fff;
  border-radius: 30rpx;
  padding: 30rpx;
}

.empty-wrap {
  padding-top: 100rpx;
}

.record-list {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.record-card {
  background-color: #fff;
  border-radius: 30rpx;
  padding: 30rpx;
  display: flex;
  align-items: center;
  gap: 30rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.02);
  transition: transform 0.2s;

  &:active {
    transform: scale(0.98);
  }

  .card-left {
    .energy-box {
      width: 120rpx;
      height: 120rpx;
      background-color: #F2F2F7;
      border-radius: 24rpx;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      
      .energy-val {
        font-size: 38rpx;
        font-weight: 800;
        color: #007AFF;
        line-height: 1;
      }
      
      .energy-unit {
        font-size: 22rpx;
        color: #8E8E93;
        font-weight: 600;
        margin-top: 4rpx;
      }
    }
  }

  .card-right {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 16rpx;

    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;

      .record-time {
        font-size: 30rpx;
        font-weight: 700;
        color: #1C1C1E;
      }

      .arrow-icon-text {
        font-size: 24rpx;
        color: #C7C7CC;
        font-weight: 400;
      }
    }

    .meta-grid {
      display: flex;
      gap: 24rpx;

      .meta-item {
        display: flex;
        align-items: center;
        gap: 8rpx;
        font-size: 24rpx;
        color: #8E8E93;
        font-weight: 500;

        .meta-icon-text {
          font-size: 20rpx;
          color: #AEAEB2;
          font-weight: bold;
        }
      }
    }
  }
}

.load-status {
  padding: 30rpx 0;
}
</style>
