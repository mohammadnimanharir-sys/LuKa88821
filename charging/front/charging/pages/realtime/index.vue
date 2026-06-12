<template>
  <view class="container">
    <uv-navbar 
      title="实时状态监控" 
      :fixed="true" 
      :placeholder="true"
      bg-color="#F2F2F7"
      title-style="font-weight: bold; color: #1C1C1E; font-size: 34rpx;"
      auto-back
    />

    <!-- 连接状态提醒 (更加柔和的警告) -->
    <view v-if="showWsBanner" class="alert-banner-soft">
      <view class="alert-content">
        <uv-icon class="alert-icon-text" name="warning-fill" color="#FF9500" :size="18" />
        <text class="alert-text">连接已断开，正在自动重连...</text>
      </view>
      <uv-loading-icon color="#FF9500" :size="24" />
    </view>

    <scroll-view scroll-y class="content-scroll">
      <view class="page-padding">
        <!-- 状态概览卡片 -->
        <status-card :data="statusData" :display-status="effectiveStatus" :cutoff-reason="deviceStore.cutoffReason" />

        <!-- 实时参数网格 (现代化卡片) -->
        <view class="metrics-grid">
          <view class="metric-card-modern">
            <view class="card-left bg-blue-light">
              <uv-icon class="metric-icon-text" name="level" color="#007AFF" :size="22" />
            </view>
            <view class="card-right">
              <text class="label">实时电压</text>
              <view class="value-row">
                <text class="value">{{ fmt(realtimeData?.data?.voltage) }}</text>
                <text class="unit">V</text>
              </view>
            </view>
          </view>

          <view class="metric-card-modern">
            <view class="card-left bg-green-light">
              <uv-icon class="metric-icon-text" name="arrow-upward" color="#34C759" :size="22" />
            </view>
            <view class="card-right">
              <text class="label">实时电流</text>
              <view class="value-row">
                <text class="value">{{ fmt(realtimeData?.data?.current) }}</text>
                <text class="unit">A</text>
              </view>
            </view>
          </view>

          <view class="metric-card-modern">
            <view class="card-left bg-orange-light">
              <uv-icon class="metric-icon-text" name="integral" color="#FF9500" :size="22" />
            </view>
            <view class="card-right">
              <text class="label">输出功率</text>
              <view class="value-row">
                <text class="value">{{ fmt(realtimeData?.data?.power) }}</text>
                <text class="unit">W</text>
              </view>
            </view>
          </view>

          <view class="metric-card-modern">
            <view class="card-left" :class="tempStatus.bgLight">
              <uv-icon class="metric-icon-text" name="arrow-up-fill" :color="tempStatus.iconColor" :size="22" />
            </view>
            <view class="card-right">
              <text class="label">设备温度</text>
              <view class="value-row">
                <text class="value" :class="tempStatus.textColor">{{ fmt(realtimeData?.data?.temperature) }}</text>
                <text class="unit">℃</text>
              </view>
            </view>
          </view>
        </view>

        <!-- 趋势图表区 (ChartView 已优化) -->
        <chart-view />

        <!-- 远程控制面板 -->
        <control-panel
          ref="ctrlPanelRef"
          :device-id="deviceId"
          :ctrl-loading="ctrlLoading"
          :ctrl-result="ctrlResult"
          @control="onControl"
        />
        
        <view class="bottom-safe" />
      </view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { onLoad, onShow, onHide, onUnload } from '@dcloudio/uni-app'
import { useDeviceStore, useWebsocketStore } from '@/store'
import { cutoffCharging, resumeCharging, resetDevice } from '@/api/control'
import StatusCard from './components/StatusCard.vue'
import ChartView from './components/ChartView.vue'
import ControlPanel from './components/ControlPanel.vue'

const deviceStore = useDeviceStore()
const wsStore = useWebsocketStore()

const deviceId = ref('')
const deviceDbId = ref('')
const refreshTimer = ref(null)
const durationTimer = ref(null)
const fastRefreshTimer = ref(null)
const ctrlTimeoutTimer = ref(null)  // 指令超时兜底定时器
const durationAnchor = ref({ seconds: 0, at: 0, status: 'stopped' })
const displayedDuration = ref(0)
const ctrlLoading = ref('')         // 非空表示指令进行中（cutoff / resume / reset）
const ctrlResult = ref('')          // 'success' | 'fail' | '' — 用于触发子组件成功动画
const ctrlPanelRef = ref(null)

// 追踪当前进行的操作（不受 ctrlLoading 清空影响，用于轮询确认）
let pendingAction = null

// 直接用 ref 控制显示状态，click 时直接赋值，不走 computed 派生链
// 'charging' | 'stopped' | 'offline' | 'fault' | null
const displayStatus = ref(null)

const realtimeData = computed(() => deviceStore.realtimeData)
const wsConnected = computed(() => wsStore.connected)
const showWsBanner = computed(() => wsStore.everConnected && !wsConnected.value)

const normalizeStatus = (s) => {
  if (!s) return 'stopped'
  if (s === 'online') return 'stopped'
  if (s === 'charging') return 'charging'
  if (s === 'offline') return 'offline'
  if (s === 'fault') return 'fault'
  return 'stopped'
}

const deviceStatusFallback = computed(() => {
  const current = deviceStore.currentDevice
  if (current && current.device_id === deviceId.value && current.status) return current.status
  const fromList = deviceStore.deviceList?.find(d => d.device_id === deviceId.value)?.status
  return fromList || null
})

const effectiveStatus = computed(() => {
  // 本地覆盖优先（切断/恢复时立即生效）
  if (displayStatus.value) return displayStatus.value
  // WebSocket 已连接时才信任实时数据，否则只认设备库状态
  const liveStatus = wsConnected.value && realtimeData.value?.device_id === deviceId.value
    ? realtimeData.value?.data?.status
    : null
  const rawStatus = liveStatus || deviceStatusFallback.value || 'stopped'
  const normalized = normalizeStatus(rawStatus)
  // 【关键兜底】如果后端 status 是 online/Stopped 但实际有电压电流（设备在充电）
  // 则强制显示为 charging，避免因状态同步延迟导致界面显示错误
  const rtData = realtimeData.value?.device_id === deviceId.value ? realtimeData.value?.data : null
  if (normalized === 'stopped' && rtData) {
    const v = Number(rtData.voltage)
    const c = Number(rtData.current)
    if (v > 1 && c > 0.1) return 'charging'
  }
  return normalized
})

const statusData = computed(() => ({
  status: effectiveStatus.value,
  charged_kwh: realtimeData.value?.device_id === deviceId.value ? realtimeData.value?.data?.charged_kwh : undefined,
  duration: displayStatus.value === 'stopped' ? 0 : displayedDuration.value
}))

const tempStatus = computed(() => {
  const t = realtimeData.value?.device_id === deviceId.value ? (realtimeData.value?.data?.temperature || 0) : 0
  if (t > 65) return { bgLight: 'bg-red-light', textColor: 'text-red', iconColor: '#FF3B30' }
  if (t > 50) return { bgLight: 'bg-orange-light', textColor: 'text-orange', iconColor: '#FF9500' }
  return { bgLight: 'bg-teal-light', textColor: 'text-blue', iconColor: '#007AFF' }
})

onLoad((options) => {
  deviceId.value = options.device_id || ''
  deviceDbId.value = options.id || ''

  // 每次进入页面都清空上一次的实时数据和充电时长，避免显示脏数据
  deviceStore.realtimeData = null
  deviceStore.clearChartHistory()
  durationAnchor.value = { seconds: 0, at: Date.now(), status: 'stopped' }
  displayedDuration.value = 0
  displayStatus.value = null
})

watch(
  () => realtimeData.value,
  (frame) => {
    if (!frame || frame.device_id !== deviceId.value) return
    const status = normalizeStatus(frame?.data?.status)
    const rawDuration = frame?.data?.duration
    const seconds = Number.isFinite(Number(rawDuration)) ? Math.max(0, Math.floor(Number(rawDuration))) : 0
    const ts = Number(frame?.timestamp)
    durationAnchor.value = { seconds, at: Number.isFinite(ts) ? ts * 1000 : Date.now(), status }
    displayedDuration.value = seconds
    // 后端确认后：若与本地覆盖一致则清除覆盖，否则让后端值生效
    if (displayStatus.value && status !== displayStatus.value) {
      displayStatus.value = null
    }
  },
  { immediate: true }
)

// 监听命令执行结果，收到后立即更新 UI 状态（不等轮询）
watch(
  () => wsStore.lastCommandResult,
  (result) => {
    if (!result || result.device_id !== deviceId.value) return
    if (result.result_code === 0 && result.success) {
      // 命令执行成功：清除 loading、清除超时定时器、更新状态标签
      ctrlLoading.value = ''
      ctrlResult.value = 'success'
      setTimeout(() => { ctrlResult.value = '' }, 2200)
      if (ctrlTimeoutTimer.value) { clearTimeout(ctrlTimeoutTimer.value); ctrlTimeoutTimer.value = null }
      if (result.command === 'cutoff') {
        displayStatus.value = 'stopped'
        displayedDuration.value = 0
        durationAnchor.value = { seconds: 0, at: Date.now(), status: 'stopped' }
        deviceStore.enterCutoffMode()
      } else if (result.command === 'resume' || result.command === 'reset') {
        displayStatus.value = null
        deviceStore.clearCutoffMode()
      }
      stopFastRefresh()
    } else if (result.result_code !== -1) {
      // 命令失败：清除 loading 和超时定时器，让轮询接管
      ctrlLoading.value = ''
      ctrlResult.value = 'fail'
      setTimeout(() => { ctrlResult.value = '' }, 500)
      if (ctrlTimeoutTimer.value) { clearTimeout(ctrlTimeoutTimer.value); ctrlTimeoutTimer.value = null }
      displayStatus.value = null
      stopFastRefresh()
    }
  }
)

const initData = async () => {
  // 每次进入页面都强制刷新设备列表，确保 deviceStatusFallback 拿到最新状态
  // 不依赖 storage 缓存（缓存可能是上次的 charging 状态）
  deviceStore.fetchDeviceList().catch(() => {})

  // 并行：快照拉取、图表历史初始化和 WS 连接同时发起，不互相阻塞
  const snapshotPromise = deviceDbId.value
    ? deviceStore.fetchRealtimeSnapshot(deviceDbId.value).catch(() => {})
    : Promise.resolve()
  const historyPromise = deviceDbId.value
    ? deviceStore.initChartHistory(deviceDbId.value, 10)
    : Promise.resolve()
  if (deviceId.value) {
    wsStore.connect(deviceId.value)
  }
  await Promise.all([snapshotPromise, historyPromise])

  // 【Bug修复】若快照显示设备已停止（status 非 charging/cutoff），立即清除切断模式，
  // 确保后续第一个实时帧能正常加入图表，而非因 cutoffMode=true 被冻结（voltage/current/power=0）
  const snap = deviceStore.realtimeData?.data
  if (snap && snap.status !== 'charging' && snap.status !== 'cutoff') {
    if (deviceStore.cutoffMode) {
      console.log('[initData] 快照状态为停止，清除 cutoffMode，确保首帧正常入图')
      deviceStore.clearCutoffMode()
    }
  }
}

const startRefresh = () => {
  stopRefresh()
  // 缩短轮询间隔至 2 秒，加快状态同步（小程序无 WebSocket，全靠 HTTP 轮询）
  refreshTimer.value = setInterval(() => {
    if (deviceDbId.value) {
      deviceStore.fetchRealtimeSnapshot(deviceDbId.value).catch(() => {})
    }
  }, 2000)
}

const stopRefresh = () => {
  if (refreshTimer.value) {
    clearInterval(refreshTimer.value)
    refreshTimer.value = null
  }
  stopFastRefresh()
}

/** 控制指令下发后：立即拉取快照 + 启动加速轮询（1.5s × 10次 ≈ 15秒）
 * 使用独立的 pendingAction 追踪当前操作，不依赖 ctrlLoading（因为 WebSocket 回调可能先清空 ctrlLoading） */
const startFastRefresh = () => {
  stopFastRefresh()
  let count = 0
  // 记录指令下发时的期望状态，用于轮询确认
  pendingAction = ctrlLoading.value
  const expectedAction = pendingAction
  // 立即执行第一次轮询（不等定时器）
  const doPoll = async () => {
    if (deviceDbId.value) {
      try {
        // 直接使用 fetchRealtimeSnapshot 的返回值判断状态，
        // 避免 updateRealtimeData 去重逻辑导致 store.realtimeData 未更新（timestamp 相同时被跳过）
        const freshData = await deviceStore.fetchRealtimeSnapshot(deviceDbId.value)
        // 轮询确认：使用 pendingAction 独立追踪，不受 ctrlLoading 清空影响
        if (pendingAction && pendingAction === expectedAction) {
          // 优先用 freshData 的原始状态，fallback 到 store（防止 API 返回格式不同）
          const currentStatus = freshData?.data?.status ?? deviceStore.realtimeData?.data?.status
          const confirmed =
            (expectedAction === 'cutoff' && (currentStatus === 'online' || currentStatus === 'fault')) ||
            (expectedAction === 'resume' && currentStatus === 'charging') ||
            (expectedAction === 'reset' && (currentStatus === 'online' || currentStatus === 'charging'))
          if (confirmed) {
            console.log(`[fastRefresh] 轮询确认指令成功: action=${expectedAction}, status=${currentStatus}`)
            stopFastRefresh()
            pendingAction = null
            ctrlLoading.value = ''
            ctrlResult.value = 'success'
            setTimeout(() => { ctrlResult.value = '' }, 2200)
            if (ctrlTimeoutTimer.value) { clearTimeout(ctrlTimeoutTimer.value); ctrlTimeoutTimer.value = null }
            // 同步更新本地状态覆盖层
            if (expectedAction === 'cutoff') {
              displayStatus.value = 'stopped'
              deviceStore.enterCutoffMode()
            } else {
              displayStatus.value = null
              deviceStore.clearCutoffMode()
            }
          }
        }
      } catch (_) {}
    }
    count++
    if (count >= 10) {
      console.log('[fastRefresh] 轮询超时，停止')
      stopFastRefresh()
      pendingAction = null
    }
  }
  // 立即执行第1次
  doPoll()
  // 之后每 1.5 秒轮询一次（比之前的 2s 更快）
  fastRefreshTimer.value = setInterval(doPoll, 1500)
}

const stopFastRefresh = () => {
  if (fastRefreshTimer.value) {
    clearInterval(fastRefreshTimer.value)
    fastRefreshTimer.value = null
  }
  pendingAction = null
}

const startDurationTick = () => {
  stopDurationTick()
  durationTimer.value = setInterval(() => {
    if (durationAnchor.value.status !== 'charging') return
    const diff = Math.floor((Date.now() - durationAnchor.value.at) / 1000)
    displayedDuration.value = durationAnchor.value.seconds + Math.max(0, diff)
  }, 1000)
}

const stopDurationTick = () => {
  if (durationTimer.value) {
    clearInterval(durationTimer.value)
    durationTimer.value = null
  }
}

onShow(() => {
  initData().catch(() => {})
  startRefresh()
  if (durationAnchor.value.status === 'charging') {
    const diff = Math.floor((Date.now() - durationAnchor.value.at) / 1000)
    displayedDuration.value = durationAnchor.value.seconds + Math.max(0, diff)
  }
  startDurationTick()
})

onHide(() => {
  stopRefresh()
  if (durationAnchor.value.status === 'charging') {
    durationAnchor.value = { ...durationAnchor.value, seconds: displayedDuration.value, at: Date.now() }
  }
  stopDurationTick()
})

onUnload(() => {
  wsStore.disconnect()
  stopRefresh()
  stopDurationTick()
  stopFastRefresh()
  if (ctrlTimeoutTimer.value) { clearTimeout(ctrlTimeoutTimer.value); ctrlTimeoutTimer.value = null }
})

const fmt = (val) => (val != null ? Number(val).toFixed(1) : '--')

const onControl = ({ action }) => {
  ctrlLoading.value = action   // 覆盖层由 ctrlLoading prop 直接驱动，无需额外调用

  // 超时兜底：最多等待 25 秒，若 WS 一直断连未收到 command_result，强制清除动画
  if (ctrlTimeoutTimer.value) clearTimeout(ctrlTimeoutTimer.value)
  ctrlTimeoutTimer.value = setTimeout(() => {
    if (ctrlLoading.value === action) {
      console.warn('[control] 指令超时，强制清除等待动画')
      stopFastRefresh()   // 停止轮询并清空 pendingAction
      ctrlLoading.value = ''
      uni.showToast({ title: '指令超时，请检查设备是否在线', icon: 'none', duration: 3000 })
    }
  }, 25000)

  const apiMap = { cutoff: cutoffCharging, resume: resumeCharging, reset: resetDevice }
  const apiFn = apiMap[action]
  if (!apiFn) { ctrlLoading.value = ''; return }

  apiFn(deviceId.value)
    .then(() => {
      uni.showToast({ title: '指令已下发，等待设备响应...', icon: 'none', duration: 2000 })
      // 指令下发后立即拉取快照，加快状态同步（小程序无 WS，需主动拉取）
      if (deviceDbId.value) {
        deviceStore.fetchRealtimeSnapshot(deviceDbId.value)
          .then(() => {
            // 快照返回后，若状态已变化，立即停止 fastRefresh 避免重复确认
            const snapStatus = deviceStore.realtimeData?.data?.status
            if (action === 'cutoff' && (snapStatus === 'online' || snapStatus === 'fault')) {
              stopFastRefresh()
              pendingAction = null
              ctrlLoading.value = ''
              ctrlResult.value = 'success'
              setTimeout(() => { ctrlResult.value = '' }, 2200)
              if (ctrlTimeoutTimer.value) { clearTimeout(ctrlTimeoutTimer.value); ctrlTimeoutTimer.value = null }
            } else if ((action === 'resume' || action === 'reset') && snapStatus === 'charging') {
              stopFastRefresh()
              pendingAction = null
              ctrlLoading.value = ''
              ctrlResult.value = 'success'
              setTimeout(() => { ctrlResult.value = '' }, 2200)
              if (ctrlTimeoutTimer.value) { clearTimeout(ctrlTimeoutTimer.value); ctrlTimeoutTimer.value = null }
              displayStatus.value = null
              deviceStore.clearCutoffMode()
            }
          })
          .catch(() => {})
      }
    })
    .catch(() => {
      uni.showToast({ title: '指令发送失败', icon: 'none' })
      stopFastRefresh()   // 停止轮询并清空 pendingAction
      ctrlLoading.value = ''
      if (ctrlTimeoutTimer.value) { clearTimeout(ctrlTimeoutTimer.value); ctrlTimeoutTimer.value = null }
    })

  // 切断：本地立即切状态 + 进入切断模式 + 加速轮询
  if (action === 'cutoff') {
    displayStatus.value = 'stopped'
    displayedDuration.value = 0
    durationAnchor.value = { seconds: 0, at: Date.now(), status: 'stopped' }
    deviceStore.enterCutoffMode()
    startFastRefresh()
  }
  // 恢复/复位：清除本地覆盖 + 清除切断模式 + 立即拉取快照 + 启动加速轮询尽快看到新状态
  // 立即拉取快照是为了确保第一个帧不在 cutoffMode=true 的冻结状态下被处理
  if (action === 'resume' || action === 'reset') {
    displayStatus.value = null
    deviceStore.clearCutoffMode()
    if (deviceDbId.value) deviceStore.fetchRealtimeSnapshot(deviceDbId.value).catch(() => {})
    startFastRefresh()
  }
}
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
  display: flex;
  flex-direction: column;
}

.alert-banner-soft {
  background-color: #FFF7EB;
  margin: 20rpx 32rpx 0;
  padding: 16rpx 24rpx;
  border-radius: 16rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border: 1rpx solid rgba(255, 149, 0, 0.1);
  
  .alert-content {
    display: flex;
    align-items: center;
    gap: 12rpx;
  }

  .alert-icon-text {
    font-size: 28rpx;
    color: #FF9500;
    font-weight: bold;
  }
  
  .alert-text {
    font-size: 24rpx;
    color: #FF9500;
    font-weight: 600;
  }
}

.content-scroll {
  flex: 1;
  height: 0; // 关键：配合 flex:1 实现局部滚动
}

.page-padding {
  padding: 24rpx 32rpx 60rpx;
}

.metrics-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20rpx;
  margin-top: 24rpx;
}

.metric-card-modern {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 24rpx;
  display: flex;
  align-items: center;
  gap: 20rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.03);
  
  .card-left {
    width: 88rpx;
    height: 88rpx;
    border-radius: 24rpx;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    
    .metric-icon-text {
      font-size: 36rpx;
      font-weight: 800;
    }

    &.bg-blue-light { background-color: #E5F2FF; }
    &.bg-green-light { background-color: #EBF9EE; }
    &.bg-orange-light { background-color: #FFF7EB; }
    &.bg-red-light { background-color: #FFF2F0; }
    &.bg-teal-light { background-color: #E6F7FF; }
  }
  
  .card-right {
    flex: 1;
    display: flex;
    flex-direction: column;
    
    .label {
      font-size: 24rpx;
      color: #8E8E93;
      font-weight: 600;
      margin-bottom: 4rpx;
    }
    
    .value-row {
      display: flex;
      align-items: baseline;
      gap: 4rpx;
      
      .value {
        font-size: 38rpx;
        font-weight: 700;
        color: #1C1C1E;
        
        &.text-red { color: #FF3B30; }
        &.text-orange { color: #FF9500; }
        &.text-blue { color: #007AFF; }
      }
      
      .unit {
        font-size: 22rpx;
        color: #AEAEB2;
        font-weight: 600;
      }
    }
  }
}

.bottom-safe {
  height: calc(env(safe-area-inset-bottom) + 40rpx);
}
</style>
