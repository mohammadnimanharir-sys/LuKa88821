<template>
  <view class="container">
    <!-- 自定义导航栏 -->
    <uv-navbar 
      title="充电详情" 
      :fixed="true" 
      :placeholder="true"
      bg-color="#F2F2F7"
      title-style="font-weight: bold; color: #1C1C1E;"
      autoBack
    />

    <view v-if="loading && !detail" class="loading-state">
      <uv-skeleton :loading="true" :rows="10" border-radius="24rpx" />
    </view>

    <scroll-view v-else-if="detail" scroll-y class="scroll-content">
      <!-- 能量英雄卡片 -->
      <view class="hero-section">
        <view class="hero-card">
          <view class="hero-bg-glow"></view>
          <view class="hero-main">
            <text class="hero-label">本次充电</text>
            <view class="hero-value-wrap">
              <text class="hero-value">{{ detail.energy_kwh }}</text>
              <text class="hero-unit">kWh</text>
            </view>
            <view class="hero-footer">
              <view class="footer-item">
                <uv-icon class="hero-icon-text" name="clock" color="rgba(255,255,255,0.9)" :size="14" />
                <text>{{ formatDuration(detail.duration) }}</text>
              </view>
              <view class="footer-divider"></view>
              <view class="footer-item">
                <uv-icon class="hero-icon-text" name="calendar" color="rgba(255,255,255,0.9)" :size="14" />
                <text>{{ formatTimeShort(detail.start_time) }}</text>
              </view>
            </view>
          </view>
        </view>
      </view>

      <!-- 核心指标网格 -->
      <view class="metrics-grid">
        <view class="metric-card">
          <view class="metric-icon" style="background-color: rgba(0, 122, 255, 0.1);">
            <uv-icon class="metric-icon-text" name="integral" color="#007AFF" :size="20" />
          </view>
          <text class="metric-label">平均功率</text>
          <text class="metric-value">{{ detail.avg_power }}<text class="unit">W</text></text>
        </view>
        
        <view class="metric-card">
          <view class="metric-icon" style="background-color: rgba(255, 149, 0, 0.1);">
            <uv-icon class="metric-icon-text" name="warning" color="#FF9500" :size="20" />
          </view>
          <text class="metric-label">最高温度</text>
          <text class="metric-value">{{ detail.max_temperature }}<text class="unit">℃</text></text>
        </view>

        <view class="metric-card">
          <view class="metric-icon" style="background-color: rgba(255, 59, 48, 0.1);">
            <uv-icon class="metric-icon-text" name="warning-fill" color="#FF3B30" :size="20" />
          </view>
          <text class="metric-label">预警次数</text>
          <text class="metric-value" :class="{ 'text-danger': detail.alert_count > 0 }">{{ detail.alert_count }}<text class="unit">次</text></text>
        </view>

        <view class="metric-card">
          <view class="metric-icon" style="background-color: rgba(52, 199, 89, 0.1);">
            <uv-icon class="metric-icon-text" name="checkmark-circle-fill" color="#34C759" :size="20" />
          </view>
          <text class="metric-label">结束原因</text>
          <text class="metric-value small">{{ detail.stop_reason || '正常结束' }}</text>
        </view>
      </view>

      <!-- 详细时间卡片 -->
      <view class="detail-section">
        <view class="section-title">时间信息</view>
        <view class="info-list-card">
          <view class="info-item">
            <text class="info-label">开始时间</text>
            <text class="info-value">{{ formatTimeFull(detail.start_time) }}</text>
          </view>
          <view class="info-item">
            <text class="info-label">结束时间</text>
            <text class="info-value">{{ formatTimeFull(detail.end_time) }}</text>
          </view>
          <view class="info-item">
            <text class="info-label">总计用时</text>
            <text class="info-value">{{ formatDurationFull(detail.duration) }}</text>
          </view>
        </view>
      </view>

      <!-- 趋势图表卡片 -->
      <view class="chart-section">
        <view class="section-title">充电趋势</view>
        <view class="chart-card">
          <view class="chart-tabs-wrapper">
            <view class="chart-tabs">
              <view
                v-for="tab in tabs"
                :key="tab.key"
                class="tab-item"
                :class="{ active: activeTab === tab.key }"
                @click="activeTab = tab.key"
              >
                {{ tab.label }}
              </view>
              <view class="tab-slider" :style="sliderStyle"></view>
            </view>
          </view>
          
          <view class="chart-container">
            <qiun-data-charts
              type="area"
              :opts="dynamicChartOpts"
              :chartData="currentChartData"
              canvas-id="historyDetailChart"
              :ontouch="true"
            />
          </view>
        </view>
      </view>
      
      <view class="safe-area-inset-bottom"></view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { getChargingDetail, getHistoryData } from '@/api/charging'

const id = ref('')
const detail = ref(null)
const loading = ref(false)
const activeTab = ref('voltage')
const tabs = [
  { key: 'voltage',     label: '电压' },
  { key: 'current',     label: '电流' },
  { key: 'temperature', label: '温度' }
]

const historyData = ref({ voltage: [], current: [], temperature: [], timestamps: [] })

const sliderStyle = computed(() => {
  const index = tabs.findIndex(t => t.key === activeTab.value)
  return {
    transform: `translateX(${index * 100}%)`,
    width: `${100 / tabs.length}%`
  }
})

const currentChartData = computed(() => {
  const seriesColor = {
    voltage: '#007AFF',
    current: '#34C759',
    temperature: '#FF9500'
  }
  
  return {
    categories: historyData.value.timestamps || [],
    series: [{
      name: tabs.find(t => t.key === activeTab.value)?.label || '',
      data: historyData.value[activeTab.value] || [],
      color: seriesColor[activeTab.value],
      textColor: seriesColor[activeTab.value]
    }]
  }
})

const chartOpts = {
  color: ['#007AFF', '#34C759', '#FF9500'],
  padding: [15, 15, 0, 5],
  enableScroll: false,
  legend: { show: false },
  xAxis: {
    disableGrid: true,
    labelCount: 5,
    fontSize: 10,
    axisLine: false,
    fontColor: '#8E8E93'
  },
  yAxis: {
    gridType: 'dash',
    dashLength: 2,
    gridColor: '#E5E5EA',
    splitNumber: 5,
    data: [{
      axisLine: false,
      fontColor: '#8E8E93',
      fontSize: 10
    }]
  },
  dataPointShape: false,
  dataLabel: false,
  extra: { 
    area: {
      type: 'curve',
      opacity: 0.1,
      addLine: true,
      width: 2,
      gradient: true
    },
    markLine: {
      show: true,
      dashLength: 4,
      labelAlign: 'right',
      labelPadding: 3,
      fontSize: 10,
      labelFontColor: '#8E8E93'
    }
  }
}

const dynamicChartOpts = computed(() => {
  const data = historyData.value[activeTab.value] || []
  const validData = data.filter(v => v !== null && v !== undefined)
  
  const opts = JSON.parse(JSON.stringify(chartOpts))
  if (validData.length > 0) {
    const max = Math.max(...validData)
    const min = Math.min(...validData)
    const avg = parseFloat((validData.reduce((a, b) => a + b, 0) / validData.length).toFixed(2))
    
    opts.extra.markLine.data = [
      { value: max, label: 'Max:' + max, lineColor: '#FF3B30' },
      { value: min, label: 'Min:' + min, lineColor: '#34C759' },
      { value: avg, label: 'Avg:' + avg, lineColor: '#FF9500' }
    ]
  }
  return opts
})

const loadData = async () => {
  loading.value = true
  try {
    const [detailRes, histRes] = await Promise.all([
      getChargingDetail(id.value),
      getHistoryData({ record_id: id.value, limit: 10 })
    ])
    detail.value = detailRes
    historyData.value = histRes
  } catch (e) {
    uni.showToast({ title: '加载失败', icon: 'none' })
  } finally {
    loading.value = false
  }
}

const formatTimeShort = (ts) => {
  if (!ts) return ''
  // ts 现在是秒级时间戳，乘以1000转为毫秒
  const d = new Date(Number(ts) * 1000)
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const formatTimeFull = (ts) => {
  if (!ts) return '--'
  // ts 现在是秒级时间戳，乘以1000转为毫秒
  const d = new Date(Number(ts) * 1000)
  return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}`
}

const formatDuration = (s) => {
  if (!s) return '--'
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  return h > 0 ? `${h}h ${m}m` : `${m}m`
}

const formatDurationFull = (s) => {
  if (!s) return '--'
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  let res = ''
  if (h > 0) res += `${h}小时`
  if (m > 0 || h > 0) res += `${m}分钟`
  res += `${sec}秒`
  return res
}

onLoad((options) => {
  id.value = options.id
  loadData()
})
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
}

.loading-state {
  padding: 40rpx;
}

.scroll-content {
  height: calc(100vh - 88rpx);
}

.hero-section {
  padding: 30rpx 40rpx;
}

.hero-card {
  background: linear-gradient(135deg, #1C1C1E, #3A3A3C);
  border-radius: 40rpx;
  padding: 60rpx 40rpx;
  position: relative;
  overflow: hidden;
  box-shadow: 0 20rpx 40rpx rgba(0,0,0,0.15);

  .hero-bg-glow {
    position: absolute;
    top: -50%;
    right: -20%;
    width: 300rpx;
    height: 300rpx;
    background: radial-gradient(circle, rgba(0,122,255,0.2) 0%, transparent 70%);
    pointer-events: none;
  }

  .hero-main {
    position: relative;
    z-index: 1;
    display: flex;
    flex-direction: column;
    align-items: center;

    .hero-label {
      font-size: 26rpx;
      color: rgba(255,255,255,0.6);
      font-weight: 500;
      margin-bottom: 20rpx;
    }

    .hero-value-wrap {
      display: flex;
      align-items: baseline;
      margin-bottom: 40rpx;

      .hero-value {
        font-size: 96rpx;
        font-weight: 800;
        color: #fff;
        line-height: 1;
      }

      .hero-unit {
        font-size: 34rpx;
        font-weight: 600;
        color: rgba(255,255,255,0.8);
        margin-left: 12rpx;
      }
    }

    .hero-footer {
      width: 100%;
      display: flex;
      justify-content: center;
      align-items: center;
      gap: 30rpx;
      padding-top: 30rpx;
      border-top: 1rpx solid rgba(255,255,255,0.1);

      .footer-item {
        display: flex;
        align-items: center;
        gap: 10rpx;
        font-size: 26rpx;
        color: rgba(255,255,255,0.7);
        font-weight: 500;

        .hero-icon-text {
          font-size: 22rpx;
          color: rgba(255,255,255,0.5);
          font-weight: bold;
        }
      }

      .footer-divider {
        width: 1rpx;
        height: 24rpx;
        background-color: rgba(255,255,255,0.2);
      }
    }
  }
}

.metrics-grid {
  padding: 0 40rpx;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24rpx;
  margin-bottom: 40rpx;
}

.metric-card {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 30rpx;
  display: flex;
  flex-direction: column;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.02);

  .metric-icon {
    width: 64rpx;
    height: 64rpx;
    border-radius: 20rpx;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 20rpx;

    .metric-icon-text {
      font-size: 26rpx;
      font-weight: bold;
    }
  }

  .metric-label {
    font-size: 24rpx;
    color: #8E8E93;
    font-weight: 600;
    margin-bottom: 8rpx;
  }

  .metric-value {
    font-size: 38rpx;
    font-weight: 700;
    color: #1C1C1E;
    
    &.small { font-size: 30rpx; }
    &.text-danger { color: #FF3B30; }

    .unit {
      font-size: 24rpx;
      margin-left: 4rpx;
      color: #8E8E93;
    }
  }
}

.detail-section, .chart-section {
  padding: 0 40rpx;
  margin-bottom: 40rpx;
}

.section-title {
  font-size: 32rpx;
  font-weight: 700;
  color: #1C1C1E;
  margin-bottom: 20rpx;
  padding-left: 10rpx;
}

.info-list-card {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 10rpx 30rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.02);

  .info-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 30rpx 0;
    border-bottom: 1rpx solid #F2F2F7;

    &:last-child { border-bottom: none; }

    .info-label {
      font-size: 30rpx;
      color: #8E8E93;
      font-weight: 500;
    }

    .info-value {
      font-size: 30rpx;
      color: #1C1C1E;
      font-weight: 600;
    }
  }
}

.chart-card {
  background-color: #fff;
  border-radius: 40rpx;
  padding: 30rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.02);

  .chart-tabs-wrapper {
    background-color: #F2F2F7;
    border-radius: 20rpx;
    padding: 6rpx;
    margin-bottom: 30rpx;
  }

  .chart-tabs {
    display: flex;
    position: relative;
    height: 64rpx;

    .tab-item {
      flex: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 26rpx;
      font-weight: 600;
      color: #8E8E93;
      position: relative;
      z-index: 1;
      transition: color 0.3s;

      &.active {
        color: #1C1C1E;
      }
    }

    .tab-slider {
      position: absolute;
      top: 0;
      left: 0;
      height: 100%;
      background-color: #fff;
      border-radius: 16rpx;
      box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.1);
      transition: transform 0.3s cubic-bezier(0.645, 0.045, 0.355, 1);
    }
  }

  .chart-container {
    height: 450rpx;
  }
}

.safe-area-inset-bottom {
  height: env(safe-area-inset-bottom);
  padding-bottom: 40rpx;
}
</style>
