<template>
  <view class="chart-section">
    <view class="chart-header">
      <view class="title-area">
        <text class="title">趋势分析</text>
        <text class="subtitle">实时监控数据变化</text>
      </view>
      <view class="chart-tip">最新 10 条数据</view>
    </view>

    <!-- 苹果风格的滑动 Tab -->
    <view class="tabs-container">
      <view class="tabs-slider-bg">
        <view 
          v-for="(tab, index) in tabs" 
          :key="tab.key"
          class="tab-item"
          :class="{ active: activeTab === tab.key }"
          @click="activeTab = tab.key"
        >
          {{ tab.label }}
        </view>
        <view 
          class="tab-slider" 
          :style="{ 
            width: `${100 / tabs.length}%`,
            left: `${(tabs.findIndex(t => t.key === activeTab) * 100) / tabs.length}%` 
          }"
        ></view>
      </view>
    </view>

    <!-- 图表容器 -->
    <view class="chart-canvas-wrap">
      <qiun-data-charts
        type="line"
        :opts="dynamicChartOpts"
        :chartData="currentChartData"
        :ontouch="true"
        canvas-id="realtimeChart"
        tooltipFormat="tooltip"
      />
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useDeviceStore } from '@/store'

const deviceStore = useDeviceStore()

const activeTab = ref('voltage')
const tabs = [
  { key: 'voltage',     label: '电压' },
  { key: 'current',     label: '电流' },
  { key: 'temperature', label: '温度' }
]

const chartOpts = {
  color: ['#007AFF'],
  padding: [15, 10, 0, 15],
  enableScroll: false,
  legend: { show: false },
  xAxis: {
    disableGrid: true,
    labelCount: 5,
    fontSize: 10,
    fontColor: '#8E8E93',
    axisLineColor: '#F2F2F7'
  },
  yAxis: {
    gridType: 'dash',
    dashLength: 4,
    gridColor: '#F2F2F7',
    data: [{
      axisLine: false,
      fontColor: '#8E8E93',
      fontSize: 10
    }]
  },
  dataPointShape: true,
  dataLabel: false,
  extra: {
    line: {
      type: 'curve',
      width: 3,
      activeType: 'none'
    },
    tooltip: {
      showBox: true,
      boxPadding: 8,
      boxRadius: 12,
      boxOpacity: 0.9,
      fontColor: '#FFFFFF',
      bgColor: '#1C1C1E'
    },
    markLine: {
      show: true,
      dashLength: 4,
      labelAlign: 'right',
      labelPadding: 5,
      fontSize: 10,
      labelFontColor: '#FFFFFF',
      labelBgColor: '#8E8E93',
      labelBgOpacity: 0.8
    }
  }
}

const currentChartData = computed(() => {
  const h = deviceStore.chartHistory
  const unitMap = { voltage: 'V', current: 'A', temperature: '℃' }
  const label = tabs.find(t => t.key === activeTab.value)?.label || ''
  
  return {
    categories: h.timestamps || [],
    series: [{
      name: `${label} (${unitMap[activeTab.value]})`,
      data: h[activeTab.value] || [],
      pointShape: 'circle',
      legendShape: 'line'
    }]
  }
})

const dynamicChartOpts = computed(() => {
  const h = deviceStore.chartHistory
  const data = h[activeTab.value] || []
  const validData = data.filter(v => v !== null && v !== undefined)
  
  const opts = JSON.parse(JSON.stringify(chartOpts))
  
  // 根据不同的 Tab 切换主色调
  const colors = {
    voltage: '#007AFF',     // 蓝色
    current: '#34C759',     // 绿色
    temperature: '#FF9500'  // 橙色
  }
  opts.color = [colors[activeTab.value]]

  if (validData.length > 0) {
    const max = Math.max(...validData)
    const min = Math.min(...validData)
    const avg = parseFloat((validData.reduce((a, b) => a + b, 0) / validData.length).toFixed(2))
    
    opts.extra.markLine.data = [
      { value: max, label: 'MAX', lineColor: '#FF3B30' },
      { value: avg, label: 'AVG', lineColor: colors[activeTab.value] }
    ]
  }
  return opts
})
</script>

<style lang="scss" scoped>
.chart-section {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 32rpx;
  margin-top: 24rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.04);
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 32rpx;
  
  .title-area {
    .title {
      font-size: 30rpx;
      font-weight: 700;
      color: #1C1C1E;
      display: block;
    }
    .subtitle {
      font-size: 22rpx;
      color: #AEAEB2;
      margin-top: 4rpx;
    }
  }
  
  .chart-tip {
    font-size: 20rpx;
    color: #C7C7CC;
    background-color: #F2F2F7;
    padding: 4rpx 12rpx;
    border-radius: 8rpx;
  }
}

.tabs-container {
  margin-bottom: 32rpx;
  
  .tabs-slider-bg {
    position: relative;
    background-color: #F2F2F7;
    height: 72rpx;
    border-radius: 18rpx;
    display: flex;
    padding: 4rpx;
    
    .tab-item {
      flex: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 24rpx;
      color: #8E8E93;
      font-weight: 500;
      z-index: 2;
      transition: color 0.3s;
      
      &.active {
        color: #1C1C1E;
        font-weight: 600;
      }
    }
    
    .tab-slider {
      position: absolute;
      top: 4rpx;
      bottom: 4rpx;
      background-color: #fff;
      border-radius: 14rpx;
      z-index: 1;
      transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
      box-shadow: 0 2rpx 8rpx rgba(0,0,0,0.05);
    }
  }
}

.chart-canvas-wrap {
  height: 440rpx;
  width: 100%;
}
</style>
