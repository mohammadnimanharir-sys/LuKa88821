<template>
  <div class="dashboard">
    <!-- 欢迎横幅 -->
    <div class="welcome-banner apple-card">
      <div class="welcome-text">
        <h2>你好，{{ auth.nickname || '管理员' }} 👋</h2>
        <p>这是今天的系统运行概况</p>
      </div>
      <div class="welcome-time">{{ currentTime }}</div>
    </div>

    <!-- 统计卡片 -->
    <div class="stat-grid">
      <div
        v-for="(card, i) in statCards"
        :key="card.label"
        :class="['stat-card', 'apple-card', card.colorClass]"
        :style="{ animationDelay: i * 0.06 + 's' }"
      >
        <div class="stat-icon-wrap">
          <span class="stat-icon" v-html="card.icon"></span>
        </div>
        <div class="stat-body">
          <div class="stat-value stat-number">{{ card.value }}</div>
          <div class="stat-label">{{ card.label }}</div>
        </div>
        <div class="stat-sub" v-if="card.sub">{{ card.sub }}</div>
      </div>
    </div>

    <!-- 图表 + 告警 -->
    <div class="content-grid">
      <!-- 设备状态饼图 -->
      <div class="chart-card apple-card">
        <div class="card-header">
          <h3 class="card-title">设备状态分布</h3>
          <div class="legend-dots">
            <span v-for="item in pieLegend" :key="item.name" class="legend-item">
              <span class="legend-dot" :style="{ background: item.color }"></span>
              {{ item.name }}
            </span>
          </div>
        </div>
        <div ref="pieChartRef" class="chart-area"></div>
      </div>

      <!-- 最新告警 -->
      <div class="alerts-card apple-card">
        <div class="card-header">
          <h3 class="card-title">最新告警</h3>
          <router-link to="/alerts" class="card-link">
            查看全部
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 12h14M12 5l7 7-7 7"/></svg>
          </router-link>
        </div>

        <div v-if="recentAlerts.length > 0" class="alert-list">
          <div
            v-for="alert in recentAlerts"
            :key="alert.id"
            :class="['alert-item', { unread: !alert.is_read }]"
            @click="$router.push('/alerts')"
          >
            <div :class="['alert-level', 'level-' + alert.type]">
              <span class="level-dot"></span>
            </div>
            <div class="alert-body">
              <div class="alert-msg">{{ alert.message }}</div>
              <div class="alert-meta">
                <span class="alert-device">{{ alert.device_name || alert.device_id }}</span>
                <span class="alert-time">{{ formatTime(alert.created_at) }}</span>
              </div>
            </div>
            <div v-if="!alert.is_read" class="unread-dot"></div>
          </div>
        </div>

        <div v-else class="empty-state">
          <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" opacity="0.3">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>
          </svg>
          <p>暂无告警，系统运行正常</p>
        </div>
      </div>
    </div>

    <!-- 设备速览 -->
    <div class="device-overview apple-card">
      <div class="card-header">
        <h3 class="card-title">设备速览</h3>
        <router-link to="/devices" class="card-link">
          管理全部
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 12h14M12 5l7 7-7 7"/></svg>
        </router-link>
      </div>

      <div class="device-grid" v-if="deviceStore.devices.length > 0">
        <div
          v-for="device in deviceStore.devices.slice(0, 8)"
          :key="device.id"
          :class="['device-card', 'status-' + device.status]"
          @click="$router.push(`/devices/${device.id}`)"
        >
          <div class="device-top">
            <div class="device-name">{{ device.device_name || device.device_id }}</div>
            <span :class="['apple-tag', device.status]">{{ statusLabel(device.status) }}</span>
          </div>
          <div class="device-loc">
            <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
            {{ device.location || '未设置位置' }}
          </div>
        </div>
      </div>

      <div v-else class="empty-state">
        <p>暂无设备，请先添加设备</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import dayjs from 'dayjs'
import { alertApi } from '@/api'
import { useDeviceStore } from '@/store/device'
import { useAuthStore } from '@/store/auth'
import { connectStatusSocket } from '@/utils/socket'

const auth = useAuthStore()
const deviceStore = useDeviceStore()
const recentAlerts = ref([])
const pieChartRef = ref(null)
const currentTime = ref(dayjs().format('YYYY年M月D日 ddd'))
let chart = null
let timer = null
let disconnectStatusSocket = null
let pollTimer = null

const startStatusPoll = () => {
  stopStatusPoll()
  // 每 15 秒静默刷新设备列表，作为 WebSocket 兜底
  pollTimer = setInterval(() => {
    deviceStore.fetchDevices().then(() => updatePieChart()).catch(() => {})
  }, 15000)
}

const stopStatusPoll = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const pieLegend = computed(() => [
  { name: '充电中', color: '#0071e3' },
  { name: '在线空闲', color: '#34c759' },
  { name: '故障', color: '#ff3b30' },
  { name: '离线', color: '#8e8e93' },
])

const statCards = computed(() => [
  {
    label: '设备总数',
    value: deviceStore.devices.length,
    colorClass: 'card-blue',
    sub: '在线 ' + (deviceStore.onlineCount + deviceStore.chargingCount) + ' 台',
    icon: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>`,
  },
  {
    label: '充电中',
    value: deviceStore.chargingCount,
    colorClass: 'card-green',
    sub: '实时监控中',
    icon: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>`,
  },
  {
    label: '故障设备',
    value: deviceStore.faultCount,
    colorClass: 'card-red',
    sub: deviceStore.faultCount > 0 ? '需要关注' : '全部正常',
    icon: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`,
  },
  {
    label: '离线设备',
    value: deviceStore.devices.filter((d) => d.status === 'offline').length,
    colorClass: 'card-gray',
    sub: '长时间未响应',
    icon: `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>`,
  },
])

async function loadAlerts() {
  try {
    const res = await alertApi.list({ page: 1, page_size: 6 })
    if (res.code === 200) recentAlerts.value = res.data.items || res.data || []
  } catch {}
}

function initPieChart() {
  if (!pieChartRef.value) return
  chart = echarts.init(pieChartRef.value)
  updatePieChart()
}

function updatePieChart() {
  if (!chart) return
  const devices = deviceStore.devices
  const data = [
    { value: devices.filter((d) => d.status === 'charging').length, name: '充电中', itemStyle: { color: '#0071e3' } },
    { value: devices.filter((d) => d.status === 'online').length, name: '在线空闲', itemStyle: { color: '#34c759' } },
    { value: devices.filter((d) => d.status === 'fault').length, name: '故障', itemStyle: { color: '#ff3b30' } },
    { value: devices.filter((d) => d.status === 'offline').length, name: '离线', itemStyle: { color: '#8e8e93' } },
  ].filter((d) => d.value > 0)

  chart.setOption({
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(255,255,255,0.95)',
      borderColor: 'rgba(0,0,0,0.1)',
      borderWidth: 1,
      textStyle: { color: '#1d1d1f', fontSize: 13 },
      formatter: '{b}: {c} 台 ({d}%)',
    },
    legend: { show: false },
    series: [{
      type: 'pie',
      radius: ['45%', '75%'],
      center: ['50%', '50%'],
      data,
      label: { show: false },
      emphasis: {
        itemStyle: { shadowBlur: 16, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.15)', scale: true },
        scaleSize: 6,
      },
    }],
  })
}

onMounted(async () => {
  await deviceStore.fetchDevices()
  loadAlerts()
  setTimeout(() => initPieChart(), 100)
  timer = setInterval(() => { currentTime.value = dayjs().format('YYYY年M月D日 ddd') }, 60000)
  // 全局状态监听：设备上下线事件到达后实时更新统计数据
  disconnectStatusSocket = connectStatusSocket((deviceId, status) => {
    deviceStore.updateDeviceStatus(deviceId, status)
    updatePieChart()
  })
  // 启动轮询兜底
  startStatusPoll()
})

onBeforeUnmount(() => {
  chart?.dispose()
  clearInterval(timer)
  if (disconnectStatusSocket) disconnectStatusSocket()
  stopStatusPoll()
})

function statusLabel(status) {
  return { online: '在线', charging: '充电中', fault: '故障', offline: '离线' }[status] || status
}

function formatTime(t) {
  return dayjs(t).format('MM-DD HH:mm')
}
</script>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-width: 1400px;
}

/* 欢迎 */
.welcome-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24px 28px;
  background: linear-gradient(135deg, rgba(0, 113, 227, 0.08), rgba(52, 199, 89, 0.06)) !important;
}

.welcome-text h2 {
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.3px;
}

.welcome-text p {
  font-size: 14px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.welcome-time {
  font-size: 14px;
  color: var(--text-tertiary);
  font-weight: 500;
}

/* 统计网格 */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.stat-card {
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  animation: cardIn 0.5s var(--ease-spring) both;
}

@keyframes cardIn {
  from { opacity: 0; transform: translateY(12px); }
  to   { opacity: 1; transform: translateY(0); }
}

.stat-icon-wrap {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.card-blue  .stat-icon-wrap { background: rgba(0, 113, 227, 0.1); color: var(--apple-blue); }
.card-green .stat-icon-wrap { background: rgba(52, 199, 89, 0.1);  color: var(--apple-green); }
.card-red   .stat-icon-wrap { background: rgba(255, 59, 48, 0.1); color: var(--apple-red); }
.card-gray  .stat-icon-wrap { background: rgba(142, 142, 147, 0.1); color: var(--apple-gray); }

.stat-body {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1;
  letter-spacing: -1px;
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
  font-weight: 500;
}

.stat-sub {
  font-size: 11px;
  color: var(--text-tertiary);
}

/* 内容区 */
.content-grid {
  display: grid;
  grid-template-columns: 380px 1fr;
  gap: 12px;
}

/* 卡片头部 */
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.card-title {
  font-size: 15px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.1px;
}

.card-link {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: var(--apple-blue);
  text-decoration: none;
  font-weight: 500;
  transition: gap var(--transition-fast);
}

.card-link:hover { gap: 6px; }

/* 图表卡片 */
.chart-card {
  padding: 20px;
}

.chart-area {
  height: 220px;
}

.legend-dots {
  display: flex;
  gap: 14px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: var(--text-secondary);
}

.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

/* 告警卡片 */
.alerts-card {
  padding: 20px;
}

.alert-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.alert-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.alert-item:hover { background: rgba(0, 0, 0, 0.03); }

.alert-level {
  flex-shrink: 0;
}

.level-dot {
  display: block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.level-emergency .level-dot { background: var(--apple-red); box-shadow: 0 0 0 3px rgba(255, 59, 48, 0.15); }
.level-protect   .level-dot { background: var(--apple-orange); box-shadow: 0 0 0 3px rgba(255, 149, 0, 0.15); }
.level-observe   .level-dot { background: var(--apple-blue); box-shadow: 0 0 0 3px rgba(0, 113, 227, 0.15); }
.level-healthy   .level-dot { background: var(--apple-green); }

.alert-body {
  flex: 1;
  min-width: 0;
}

.alert-msg {
  font-size: 13px;
  color: var(--text-primary);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.alert-meta {
  display: flex;
  gap: 8px;
  margin-top: 2px;
  font-size: 11px;
  color: var(--text-tertiary);
}

.unread-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--apple-red);
  flex-shrink: 0;
}

/* 设备速览 */
.device-overview {
  padding: 20px;
}

.device-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
}

.device-card {
  padding: 14px;
  border-radius: var(--radius-md);
  background: var(--apple-gray-light);
  cursor: pointer;
  transition: all var(--transition-fast);
  border: 1px solid transparent;
}

.device-card:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.device-card.status-charging { background: rgba(0, 113, 227, 0.06); border-color: rgba(0, 113, 227, 0.15); }
.device-card.status-fault    { background: rgba(255, 59, 48, 0.06); border-color: rgba(255, 59, 48, 0.15); }
.device-card.status-online    { background: rgba(52, 199, 89, 0.06); border-color: rgba(52, 199, 89, 0.15); }

.device-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}

.device-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 110px;
}

.device-loc {
  font-size: 11px;
  color: var(--text-tertiary);
  display: flex;
  align-items: center;
  gap: 4px;
}

/* 空状态 */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 32px;
  gap: 10px;
  color: var(--text-tertiary);
  font-size: 14px;
}
</style>
