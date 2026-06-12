<template>
  <div v-loading="pageLoading">
    <!-- 面包屑 + 标题 -->
    <div class="page-header" style="margin-bottom: 16px">
      <el-button text @click="$router.back()">
        <el-icon><ArrowLeft /></el-icon> 返回
      </el-button>
    </div>

    <el-row :gutter="16" v-if="device">
      <!-- 左列：基本信息 + 控制 -->
      <el-col :span="8">
        <!-- 基本信息卡片 -->
        <el-card shadow="never" style="margin-bottom: 16px">
          <template #header>
            <div class="card-header-row">
              <span class="card-title">设备信息</span>
              <el-tag :type="statusTagType(device.status)" effect="light">
                <span class="status-dot" :class="'dot-' + device.status" />
                {{ statusLabel(device.status) }}
              </el-tag>
            </div>
          </template>

          <el-descriptions :column="1" size="small">
            <el-descriptions-item label="设备名称">
              {{ device.device_name || '未命名' }}
            </el-descriptions-item>
            <el-descriptions-item label="型号">{{ device.device_type }}</el-descriptions-item>
            <el-descriptions-item label="安装位置">{{ device.location || '—' }}</el-descriptions-item>
            <el-descriptions-item label="最后在线">
              {{ device.last_online ? dayjs(device.last_online).format('MM-DD HH:mm:ss') : '—' }}
            </el-descriptions-item>
            <!-- 故障状态下显示切断原因 -->
            <el-descriptions-item v-if="device.status === 'fault' && realtimeData.cutoff_reason && realtimeData.cutoff_reason !== 'normal' && realtimeData.cutoff_reason !== 'manual'" label="切断原因">
              <el-tag type="danger" size="small" effect="dark">
                ⚠️ {{ cutoffReasonLabel }}
                <span v-if="realtimeData.cutoff_trigger_value" style="opacity:0.8">（触发值 {{ realtimeData.cutoff_trigger_value }}）</span>
              </el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>

        <!-- 实时数据卡片 -->
        <el-card shadow="never" style="margin-bottom: 16px">
          <template #header>
            <div class="card-header-row">
              <span class="card-title">实时数据</span>
              <el-tag :type="riskTagType" size="small" effect="dark">{{ riskLabel }}</el-tag>
            </div>
          </template>

          <div class="realtime-grid">
            <div class="rt-item" v-for="item in realtimeItems" :key="item.label">
              <div class="rt-value">{{ item.value }}</div>
              <div class="rt-label">{{ item.label }}</div>
            </div>
          </div>

          <div class="ws-status">
            <span :class="wsConnected ? 'ws-on' : 'ws-off'">
              ● {{ wsConnected ? 'WebSocket 实时连接中' : '未连接实时推送' }}
            </span>
          </div>
        </el-card>

        <!-- 远程控制卡片 -->
        <el-card shadow="never" class="control-card">
          <template #header>
            <span class="card-title">远程控制</span>
          </template>
          <div class="control-btns">
            <!-- 切断 -->
            <div class="btn-wrap">
              <transition name="fade">
                <div v-if="ctrlLoading" class="btn-overlay">
                  <div class="btn-spinner">
                    <div class="pulse-ring"></div>
                    <div class="pulse-ring delay1"></div>
                    <div class="pulse-dot"></div>
                    <div class="btn-label">{{ ctrlLoading === 'cutoff' ? activeBtnLabel : inactiveBtnLabel }}</div>
                    <div class="btn-progress-track">
                      <div class="btn-progress-bar" :style="{ width: progressPct + '%' }"></div>
                    </div>
                  </div>
                </div>
              </transition>
              <el-button
                type="danger"
                :icon="SwitchButton"
                :disabled="!!ctrlLoading"
                @click="handleControl('cutoff')"
                style="width: 100%"
              >切断充电回路</el-button>
            </div>
            <!-- 恢复 -->
            <div class="btn-wrap">
              <transition name="fade">
                <div v-if="ctrlLoading" class="btn-overlay">
                  <div class="btn-spinner">
                    <div class="pulse-ring"></div>
                    <div class="pulse-ring delay1"></div>
                    <div class="pulse-dot"></div>
                    <div class="btn-label">{{ ctrlLoading === 'resume' ? activeBtnLabel : inactiveBtnLabel }}</div>
                    <div class="btn-progress-track">
                      <div class="btn-progress-bar" :style="{ width: progressPct + '%' }"></div>
                    </div>
                  </div>
                </div>
              </transition>
              <el-button
                type="success"
                :icon="VideoPlay"
                :disabled="!!ctrlLoading"
                @click="handleControl('resume')"
                style="width: 100%"
              >恢复充电</el-button>
            </div>
            <!-- 复位 -->
            <div class="btn-wrap">
              <transition name="fade">
                <div v-if="ctrlLoading" class="btn-overlay">
                  <div class="btn-spinner">
                    <div class="pulse-ring"></div>
                    <div class="pulse-ring delay1"></div>
                    <div class="pulse-dot"></div>
                    <div class="btn-label">{{ ctrlLoading === 'reset' ? activeBtnLabel : inactiveBtnLabel }}</div>
                    <div class="btn-progress-track">
                      <div class="btn-progress-bar" :style="{ width: progressPct + '%' }"></div>
                    </div>
                  </div>
                </div>
              </transition>
              <el-button
                :icon="RefreshRight"
                :disabled="!!ctrlLoading"
                @click="handleControl('reset')"
                style="width: 100%"
              >设备复位</el-button>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 右列：实时曲线图 -->
      <el-col :span="16">
        <el-card shadow="never">
          <template #header>
            <div class="card-header-row">
              <span class="card-title">实时监测曲线</span>
              <el-radio-group v-model="chartMetric" size="small">
                <el-radio-button value="voltage">电压</el-radio-button>
                <el-radio-button value="current">电流</el-radio-button>
                <el-radio-button value="power">功率</el-radio-button>
                <el-radio-button value="temperature">温度</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="lineChartRef" style="height: 320px" />
        </el-card>

        <!-- BS21 电池端数据 -->
        <el-card shadow="never" style="margin-top: 16px">
          <template #header>
            <span class="card-title">BS21 电池端数据</span>
          </template>
          <el-row :gutter="12">
            <el-col :span="8">
              <div class="battery-metric">
                <div class="bm-value">{{ batteryData.voltage ?? '—' }} <span class="bm-unit">V</span></div>
                <div class="bm-label">电池包电压</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="battery-metric">
                <div class="bm-value">{{ batteryData.temp1 ?? '—' }} <span class="bm-unit">℃</span></div>
                <div class="bm-label">极耳温度</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="battery-metric">
                <div class="bm-value">{{ batteryData.temp2 ?? '—' }} <span class="bm-unit">℃</span></div>
                <div class="bm-label">表面温度</div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { SwitchButton, VideoPlay, RefreshRight } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import dayjs from 'dayjs'
import { deviceApi, controlApi } from '@/api'
import { connectDeviceSocket } from '@/utils/socket'

const route = useRoute()
const deviceId = computed(() => route.params.id)

const device = ref(null)
const pageLoading = ref(false)
const ctrlLoading = ref('')         // 非空表示指令进行中（值为命令名）
const progressPct = ref(0)          // 进度条百分比 0-100
let   progressTimer = null
const wsConnected = ref(false)
const wsDisconnectedShown = ref(false)  // 防止 WS 断开提示重复弹出
const lineChartRef = ref(null)
const chartMetric = ref('voltage')

// 实时数据
const realtimeData = ref({})
const batteryData = ref({})

// 历史数据队列（最多保留 10 个点）
const historyQueue = ref({ voltage: [], current: [], power: [], temperature: [], time: [] })
const MAX_POINTS = 10
// 是否已用历史数据初始化过图表（避免每次 applyFrame 都重复初始化）
let chartInitFromHistory = false

let chart = null
let disconnectWs = null
let pollTimer = null
let fastPollTimer = null
let fastPollCount = 0
// 切断后冻结充电数据（电压/电流/功率），仅温度继续更新
let frozenChargingSnapshot = null

const startPoll = () => {
  stopPoll()
  // 每 3 秒静默刷新实时快照，作为 WebSocket 兜底（缩短间隔加快状态同步）
  pollTimer = setInterval(async () => {
    if (!device.value) return
    try {
      const rtRes = await deviceApi.getRealtime(deviceId.value)
      if (rtRes.code === 200 && rtRes.data?.data) {
        applyFrame(rtRes.data)
        if (rtRes.data.data?.status) {
          device.value = { ...device.value, status: rtRes.data.data.status }
        }
      }
    } catch (_) {}
  }, 3000)
}

const stopPoll = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const activeBtnLabel = computed(() => {
  const m = { cutoff: '正在切断充电回路...', resume: '正在恢复充电...', reset: '正在复位设备...' }
  return m[ctrlLoading.value] || ''
})

// 非活跃按钮显示当前执行的操作名
const inactiveBtnLabel = computed(() => {
  const m = { cutoff: '切断充电进行中', resume: '恢复充电进行中', reset: '设备复位进行中' }
  return m[ctrlLoading.value] || '执行中'
})

// 进度条动画（0→100，约15秒）
function startProgress() {
  stopProgress()
  progressPct.value = 0
  const step = 100 / (15 * 4)         // 每 250ms 走一格
  progressTimer = setInterval(() => {
    if (progressPct.value < 95) {     // 最多跑到 95，等 WS 结果回来再拉满
      progressPct.value += step
    }
  }, 250)
}
function stopProgress(done = true) {
  if (progressTimer) { clearInterval(progressTimer); progressTimer = null }
  progressPct.value = done ? 100 : 0
}

// 快速轮询：控制指令下发后加速确认状态（1.5s × 10次 ≈ 15s）
const startFastPoll = async () => {
  stopFastPoll()
  fastPollCount = 0
  // 记录下发指令前的状态，用于判断命令是否生效
  const cmdBeforeStatus = device.value?.status
  const cmdType = ctrlLoading.value  // 'cutoff' | 'resume' | 'reset'

  // 单次轮询逻辑（提取为函数以便立即调用 + 定时器复用）
  const doPoll = async () => {
    if (!device.value) return
    try {
      const rtRes = await deviceApi.getRealtime(deviceId.value)
      if (rtRes.code === 200 && rtRes.data?.data) {
        applyFrame(rtRes.data)
        const s = rtRes.data.data?.status
        if (s && device.value.status !== s) {
          device.value = { ...device.value, status: s }
        }

        // 命令执行成功判定：必须命中预期状态才认为成功（避免网络抖动误判）
        if (s && cmdType) {
          const success =
            (cmdType === 'cutoff' && (s === 'online' || s === 'fault')) ||
            (cmdType === 'resume' && s === 'charging') ||
            (cmdType === 'reset' && (s === 'online' || s === 'charging'))
          console.log(`[fastPoll] ${fastPollCount+1}/10 检测到状态变化 ${cmdBeforeStatus}→${s}，命令=${cmdType}，success=${success}`)
          if (success) {
            stopFastPoll()
            stopProgress(true)
            if (window.__ctrlTimeoutTimer) { clearTimeout(window.__ctrlTimeoutTimer); window.__ctrlTimeoutTimer = null }
            // 增加状态机保护：若 ctrlLoading 已被清空（如 WS 回调已处理），不再重复弹成功消息
            if (ctrlLoading.value) {
              ctrlLoading.value = ''
              ElMessage.success('命令执行成功')
            }
          }
        }
      }
    } catch (_) {}
    fastPollCount++
    if (fastPollCount >= 10) {
      // 轮询10次(15s)仍未命中预期状态，视为命令未生效
      stopFastPoll()
      if (wsConnected.value) {
        ElMessage.warning({ message: '命令下发后设备未响应，请检查设备是否在线', grouping: true })
      } else {
        ElMessage.warning({ message: '实时连接未建立，命令状态未知，请稍后刷新页面', grouping: true })
      }
      stopProgress(false)
      ctrlLoading.value = ''
      if (window.__ctrlTimeoutTimer) { clearTimeout(window.__ctrlTimeoutTimer); window.__ctrlTimeoutTimer = null }
    }
  }

  // 立即执行第1次轮询（不等定时器，最快速度获取乐观更新后的状态）
  doPoll()
  // 之后每 1.5 秒轮询一次
  fastPollTimer = setInterval(doPoll, 1500)
}

const stopFastPoll = () => {
  if (fastPollTimer) {
    clearInterval(fastPollTimer)
    fastPollTimer = null
  }
}

const realtimeItems = computed(() => {
  const d = realtimeData.value
  // 字段名对齐：后端存 dynamic_resistance/ripple_ratio，前端显示 internal_resistance/ripple_coeff
  const internalRes = d.internal_resistance ?? d.dynamic_resistance
  const rippleVal = d.ripple_coeff ?? d.ripple_ratio
  return [
    { label: '电压', value: d.voltage != null ? `${d.voltage} V` : '—' },
    { label: '电流', value: d.current != null ? `${d.current} A` : '—' },
    { label: '功率', value: d.power != null ? `${d.power} W` : '—' },
    { label: '内阻', value: internalRes != null ? `${internalRes} mΩ` : '—' },
    { label: '温升速率', value: d.temp_rise_rate != null ? `${d.temp_rise_rate} ℃/min` : '—' },
    { label: '纹波系数', value: rippleVal != null ? `${(rippleVal * 100).toFixed(1)}%` : '—' },
  ]
})

const riskLevel = computed(() => realtimeData.value?.risk_level || 'healthy')
const riskTagType = computed(() => {
  const map = { healthy: 'success', observe: 'primary', protect: 'warning', emergency: 'danger' }
  return map[riskLevel.value] || 'info'
})
const riskLabel = computed(() => {
  const map = { healthy: '健康', observe: '观察级', protect: '防护级', emergency: '紧急级' }
  return map[riskLevel.value] || riskLevel.value
})
const cutoffReasonLabel = computed(() => {
  const map = {
    overvoltage: '电压过高',
    overcurrent:  '电流过高',
    temperature: '温度过高',
    temp_rise:   '温升速率过快',
  }
  return map[realtimeData.value?.cutoff_reason] || realtimeData.value?.cutoff_reason || '未知原因'
})

async function loadDevice() {
  pageLoading.value = true
  try {
    const res = await deviceApi.get(deviceId.value)
    if (res.code === 200) device.value = res.data

    // 1. 先尝试加载数据库中的历史数据（当前进行中记录的最近10条）
    try {
      const histRes = await deviceApi.getRealtimeHistory(deviceId.value, 10)
      if (histRes.code === 200 && histRes.data?.timestamps?.length > 0) {
        const q = historyQueue.value
        q.time = [...histRes.data.timestamps]
        q.voltage = [...histRes.data.voltage]
        q.current = [...histRes.data.current]
        q.power = [...histRes.data.power]
        q.temperature = [...histRes.data.temperature]
        // 从历史数据最后一条初始化 batteryData（供 BS21 卡片展示）
        const n = histRes.data.timestamps.length
        if (n > 0) {
          batteryData.value = {
            voltage: histRes.data.battery_voltage?.[n - 1] ?? histRes.data.voltage?.[n - 1] ?? null,
            temp1: histRes.data.temperature?.[n - 1] ?? null,
            temp2: histRes.data.battery_temp_surface?.[n - 1] ?? null,
          }
        }
        chartInitFromHistory = true
      }
    } catch (_) {}

    // 2. 加载 Redis 快照作为当前实时数据
    const rtRes = await deviceApi.getRealtime(deviceId.value)
    if (rtRes.code === 200 && rtRes.data?.data) {
      applyFrame(rtRes.data)
    }
  } finally {
    pageLoading.value = false
  }
}

function applyFrame(frame) {
  const data = frame.data || {}
  const prevStatus = realtimeData.value?.status

  // 设备 timestamp 不可靠（可能是相对时间或异常值），统一用当前本地时间
  const formatTs = () => dayjs().format('HH:mm:ss')

  // 在线状态判断：明确是 'online' 才进入（避免 relay_status=false 的充电帧误判）
  const isOnline = data.status === 'online'

  // 在线状态：冻结充电数据，仅更新温度，同时更新图表
  if (isOnline) {
    const prev = realtimeData.value
    // 第一次从充电进入在线：保存快照，用于冻结电压/电流/功率
    if (prevStatus === 'charging') {
      frozenChargingSnapshot = {
        voltage: data.voltage ?? prev?.voltage ?? null,
        current: data.current ?? prev?.current ?? null,
        power: data.power ?? prev?.power ?? null,
        charged_kwh: data.charged_kwh ?? prev?.charged_kwh ?? null,
      }
    }
    // 永远以 frozenChargingSnapshot 为基础（防止后续帧的电压覆盖冻结值）
    const frozen = frozenChargingSnapshot || {}
    realtimeData.value = {
      ...data,
      voltage: frozen.voltage ?? data.voltage ?? prev?.voltage ?? null,
      current: frozen.current ?? data.current ?? prev?.current ?? null,
      power: frozen.power ?? data.power ?? prev?.power ?? null,
      charged_kwh: frozen.charged_kwh ?? data.charged_kwh ?? prev?.charged_kwh ?? null,
      // 温度直接用新帧的值（0 也是合法温度）
      temp1: data.battery_temp_ear ?? data.temp1 ?? data.temperature ?? null,
      temp2: data.battery_temp_surface ?? data.temp2 ?? null,
    }
    // 在线状态也要更新电池端数据（切断了充电但 BS21 仍在上报温度）
    const prevBatt = batteryData.value
    batteryData.value = {
      voltage: data.battery_voltage ?? prevBatt?.voltage ?? null,
      temp1: data.battery_temp_ear ?? data.temp1 ?? data.temperature ?? prevBatt?.temp1 ?? null,
      temp2: data.battery_temp_surface ?? data.temp2 ?? prevBatt?.temp2 ?? null,
    }

    // 在线状态也推入温度数据到队列（图表只显示温度曲线）
    const ts = formatTs(tsSec)
    const q = historyQueue.value
    q.time.push(ts)
    q.temperature.push(data.battery_temp_ear ?? data.temp1 ?? data.temperature ?? null)
    if (q.time.length > MAX_POINTS) {
      for (const k of Object.keys(q)) q[k].shift()
    }
    updateChart()
    return
  }

  // 充电中：完整更新所有字段，推入完整数据队列
  realtimeData.value = data

  // BS21 电池端字段（字段名与后端 charging_service 保持一致）
  if (data.battery_voltage != null) batteryData.value.voltage = data.battery_voltage
  // battery_temp_ear / battery_temp_surface 是后端推送的真实字段名
  // temp1 / temp2 为兼容旧格式的备用字段名
  const earTemp = data.battery_temp_ear ?? data.temp1 ?? null
  const surfaceTemp = data.battery_temp_surface ?? data.temp2 ?? null
  if (earTemp != null) batteryData.value.temp1 = earTemp
  if (surfaceTemp != null) batteryData.value.temp2 = surfaceTemp

  // 推入历史队列（只有充电中才推入实时曲线）
  const ts = formatTs(tsSec)
  const q = historyQueue.value
  q.time.push(ts)
  q.voltage.push(data.voltage ?? null)
  q.current.push(data.current ?? null)
  q.power.push(data.power ?? null)
  q.temperature.push(data.temp1 ?? data.temperature ?? null)

  if (q.time.length > MAX_POINTS) {
    for (const k of Object.keys(q)) q[k].shift()
  }

  updateChart()
}

function initChart() {
  if (!lineChartRef.value) return
  chart = echarts.init(lineChartRef.value)
  updateChart()
}

const metricConfig = {
  voltage: { label: '电压 (V)', color: '#409eff' },
  current: { label: '电流 (A)', color: '#67c23a' },
  power: { label: '功率 (W)', color: '#e6a23c' },
  temperature: { label: '温度 (℃)', color: '#f56c6c' },
}

function updateChart() {
  if (!chart) return
  const m = chartMetric.value
  const cfg = metricConfig[m]
  const q = historyQueue.value
  chart.setOption({
    animation: false,
    tooltip: { trigger: 'axis' },
    grid: { left: 50, right: 20, top: 20, bottom: 40 },
    xAxis: { type: 'category', data: q.time, axisLabel: { fontSize: 11 }, boundaryGap: false },
    yAxis: { type: 'value', name: cfg.label, nameTextStyle: { fontSize: 11 } },
    series: [{
      type: 'line',
      data: q[m],
      smooth: true,
      symbol: 'none',
      lineStyle: { color: cfg.color, width: 2 },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: cfg.color + '40' }, { offset: 1, color: cfg.color + '00' }] } },
    }],
  })
}

watch(chartMetric, updateChart)

async function handleControl(cmd) {
  const labels = { cutoff: '切断充电', resume: '恢复充电', reset: '设备复位' }
  await ElMessageBox.confirm(`确定执行「${labels[cmd]}」指令？`, '确认操作', { type: 'warning' })
  ctrlLoading.value = cmd
  progressPct.value = 0
  startProgress()                      // 启动进度条动画

  // 超时兜底：命令下发后最多等待 25s，之后强制清除动画（不等 WS）
  if (window.__ctrlTimeoutTimer) clearTimeout(window.__ctrlTimeoutTimer)
  window.__ctrlTimeoutTimer = setTimeout(() => {
    if (ctrlLoading.value === cmd) {
      console.warn('[control] 命令下发超时，强制清除动画')
      stopProgress(false)
      ctrlLoading.value = ''
      ElMessage.warning('命令下发超时，请检查设备是否在线')
    }
  }, 25000)

  try {
    const res = await controlApi[cmd](device.value.device_id)
    if (res.code === 200) {
      ElMessage.info('指令已下发，等待设备响应...')
      // 不在这里清 ctrlLoading！等 WS command_result 回调或超时兜底再清
      startFastPoll()
    } else {
      if (window.__ctrlTimeoutTimer) { clearTimeout(window.__ctrlTimeoutTimer); window.__ctrlTimeoutTimer = null }
      stopFastPoll()
      ElMessage.error(res.message || '指令发送失败')
      stopProgress(false)
      ctrlLoading.value = ''
    }
  } catch (err) {
    // 控制指令采用乐观确认架构：即使 HTTP 请求失败，
    // 后台线程仍可能已成功下发华为云指令
    // 因此不弹"失败"提示，而是继续轮询等待设备状态变更
    console.warn('[handleControl] 控制指令HTTP异常（后台可能已成功下发）:', err)
    if (window.__ctrlTimeoutTimer) { clearTimeout(window.__ctrlTimeoutTimer); window.__ctrlTimeoutTimer = null }
    // 继续启动快速轮询，通过状态变化来最终确认结果
    startFastPoll()
  }
}

function statusTagType(status) {
  const map = { online: 'success', charging: 'primary', fault: 'danger', offline: 'info' }
  return map[status] || 'info'
}
function statusLabel(status) {
  const map = { online: '在线', charging: '充电中', fault: '故障', offline: '离线' }
  return map[status] || status
}

onMounted(async () => {
  await loadDevice()
  await nextTick()
  initChart()

  if (device.value) {
    disconnectWs = connectDeviceSocket(device.value.device_id, (data) => {
      wsConnected.value = true
      applyFrame(data)
      // realtime_data 帧里包含 status，同步更新设备状态标签
      if (data.data?.status) {
        device.value = { ...device.value, status: data.data.status }
      }
      // 设备端自动切断检测：cutoff_reason 非 normal/manual 时提示操作人员
      const reason = data.data?.cutoff_reason
      const reasonLabels = {
        overvoltage: '电压过高',
        overcurrent: '电流过高',
        temperature: '温度过高',
        temp_rise:   '温升速率过快',
      }
      if (reason && reason !== 'normal' && reason !== 'manual' && reason !== '') {
        const label = reasonLabels[reason] || reason
        ElMessage.warning({ message: `⚠️ 设备自动保护切断：${label}（触发值 ${data.data?.cutoff_trigger_value ?? '—'}）`, duration: 6000 })
      }
    }, (statusData) => {
      // device.status.online / offline 事件直接更新状态，不依赖属性上报
      if (statusData.status && device.value && device.value.status !== statusData.status) {
        device.value = { ...device.value, status: statusData.status }
        const labels = { online: '在线', offline: '离线', charging: '充电中', fault: '故障' }
        ElMessage({ type: 'info', message: `设备状态已更新：${labels[statusData.status] || statusData.status}`, grouping: true })
      }
    }, (cmdResult) => {
      // 命令执行结果回调（设备回复后由后端 WebSocket 推送）
      // result_code=-1: 命令已发送，等待执行（异步命令，前端保持等待）
      // result_code=0:  命令执行成功
      // 其他:          命令执行失败
      // 立即清除超时兜底定时器
      if (window.__ctrlTimeoutTimer) { clearTimeout(window.__ctrlTimeoutTimer); window.__ctrlTimeoutTimer = null }
      const cmdLabels = { cutoff: '切断充电', resume: '恢复充电', reset: '设备复位' }
      const label = cmdLabels[cmdResult.command] || cmdResult.command
      if (cmdResult.result_code === -1) {
        // 异步命令发送中，不弹消息，loading 保持
      } else if (cmdResult.success) {
        // 【关键修复】不再用 ctrlLoading 保护来跳过状态更新
        // 无论指令由谁发起（Web 或小程序），收到成功结果时都应更新状态标签
        if (ctrlLoading.value) {
          ElMessage.success({ message: `「${label}」指令执行成功`, grouping: true })
          stopProgress(true)
          ctrlLoading.value = ''
        }
        const nowTs = Math.floor(Date.now() / 1000)
        if (cmdResult.command === 'cutoff') {
          // 切断成功：冻结快照，电压/电流/功率全置0（让后续 applyFrame isOnline 分支也保持0）
          frozenChargingSnapshot = {
            voltage: 0,
            current: 0,
            power: 0,
            charged_kwh: realtimeData.value?.charged_kwh ?? null,
          }
          // 冻结显示：电压/电流/功率置0，温度保留
          realtimeData.value = {
            ...realtimeData.value,
            status: 'online',
            voltage: 0, current: 0, power: 0,
            temp1: batteryData.value?.temp1 ?? realtimeData.value?.temp1 ?? null,
            temp2: batteryData.value?.temp2 ?? realtimeData.value?.temp2 ?? null,
          }
          // 立即推一个温度点到图表（不等下一帧）
          const q = historyQueue.value
          q.time.push(dayjs().format('HH:mm:ss'))
          q.temperature.push(batteryData.value?.temp1 ?? realtimeData.value?.temp1 ?? null)
          if (q.time.length > MAX_POINTS) {
            for (const k of Object.keys(q)) q[k].shift()
          }
          updateChart()
          device.value = { ...device.value, status: 'online' }
        } else {
          // 恢复/复位：清除冻结快照，恢复充电数据
          frozenChargingSnapshot = null
          realtimeData.value = {
            ...realtimeData.value,
            status: 'charging',
            voltage: batteryData.value?.voltage ?? realtimeData.value?.voltage ?? null,
            current: batteryData.value?.current ?? realtimeData.value?.current ?? null,
            power: batteryData.value?.power ?? realtimeData.value?.power ?? null,
            temp1: batteryData.value?.temp1 ?? realtimeData.value?.temp1 ?? null,
            temp2: batteryData.value?.temp2 ?? realtimeData.value?.temp2 ?? null,
          }
          updateChart()
          device.value = { ...device.value, status: 'charging' }
        }
      } else {
        // 仅在本地有等待中的指令时才处理失败回调
        if (ctrlLoading.value) {
          ElMessage.error({ message: `「${label}」指令执行失败（code=${cmdResult.result_code}）`, grouping: true })
          stopProgress(false)
          ctrlLoading.value = ''
        }
      }
    }, (connected) => {
      // WS 连接状态变化回调
      wsConnected.value = connected
      if (!connected && !wsDisconnectedShown.value) {
        wsDisconnectedShown.value = true
        ElMessage.warning({ message: '⚠️ 实时连接已断开，数据每5秒刷新', duration: 5000 })
      } else if (connected) {
        wsDisconnectedShown.value = false
      }
    })
  }
  // 启动轮询兜底
  startPoll()
})

onBeforeUnmount(() => {
  if (disconnectWs) disconnectWs()
  if (window.__ctrlTimeoutTimer) { clearTimeout(window.__ctrlTimeoutTimer); window.__ctrlTimeoutTimer = null }
  if (chart) chart.dispose()
  stopPoll()
  stopFastPoll()
})
</script>

<style scoped>
.card-header-row { display: flex; align-items: center; justify-content: space-between; }
.card-title { font-size: 15px; font-weight: 600; color: #1a1a2e; }

.status-dot {
  display: inline-block;
  width: 6px; height: 6px;
  border-radius: 50%;
  margin-right: 4px;
}
.dot-online { background: #67c23a; }
.dot-charging { background: #409eff; }
.dot-fault { background: #f56c6c; }
.dot-offline { background: #c0c4cc; }

.realtime-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  margin-bottom: 12px;
}

.rt-item {
  background: #f5f7fa;
  border-radius: 8px;
  padding: 10px 12px;
}
.rt-value { font-size: 18px; font-weight: 700; color: #1a1a2e; }
.rt-label { font-size: 12px; color: #909399; margin-top: 2px; }

.ws-status { text-align: center; font-size: 12px; }
.ws-on { color: #67c23a; }
.ws-off { color: #c0c4cc; }

/* ---------- 按钮级互斥覆盖层动画 ---------- */
.control-card { position: relative; }
.control-btns { display: flex; flex-direction: column; gap: 10px; }

.btn-wrap { position: relative; }

.btn-overlay {
  position: absolute; inset: 0; z-index: 10;
  display: flex; align-items: center; justify-content: center;
  border-radius: 4px;
  background: rgba(255,255,255,.85); backdrop-filter: blur(4px);
}
.btn-spinner {
  position: relative; width: 80px; height: 80px;
  display: flex; align-items: center; justify-content: center;
  flex-direction: column;
}
/* 脉冲光环 ×2 */
.btn-spinner .pulse-ring {
  position: absolute; width: 70px; height: 70px;
  border: 3px solid rgba(64,158,255,.45);
  border-radius: 50%;
  animation: pulsate 1.8s ease-out infinite;
}
.btn-spinner .pulse-ring.delay1 { animation-delay: .6s; }
/* 中心圆点 */
.btn-spinner .pulse-dot {
  width: 12px; height: 12px;
  background: #409eff; border-radius: 50%;
  box-shadow: 0 0 10px rgba(64,158,255,.55);
  animation: throb 1.2s ease-in-out infinite;
}
.btn-label {
  margin-top: 10px; font-size: 12px; font-weight: 600;
  color: #303133; letter-spacing: .5px;
}
.btn-progress-track {
  margin-top: 8px; width: 80px; height: 3px;
  background: #ebeef5; border-radius: 2px; overflow: hidden;
}
.btn-progress-bar {
  height: 100%; width: 0;
  background: linear-gradient(90deg, #409eff, #67c23a);
  border-radius: 2px; transition: width .25s linear;
}
.fade-enter-active, .fade-leave-active { transition: opacity .3s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

@keyframes pulsate {
  0%   { transform: scale(.8); opacity: 1; }
  100% { transform: scale(1.8); opacity: 0; }
}
@keyframes throb {
  0%, 100% { transform: scale(1); }
  50%       { transform: scale(1.35); }
}
.battery-metric {
  text-align: center;
  padding: 12px 0;
  border-radius: 8px;
  background: #f5f7fa;
}
.bm-value { font-size: 22px; font-weight: 700; color: #1a1a2e; }
.bm-unit { font-size: 13px; font-weight: 400; color: #909399; }
.bm-label { font-size: 12px; color: #909399; margin-top: 4px; }

</style>
