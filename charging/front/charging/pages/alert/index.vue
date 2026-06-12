<template>
  <view class="container">
    <uv-navbar
      title="预警记录"
      :fixed="true"
      :placeholder="true"
      bg-color="#F2F2F7"
      title-style="font-weight: bold; color: #1C1C1E;"
      left-icon=""
    />

    <scroll-view scroll-y class="scroll-content" refresher-enabled :refresher-triggered="refreshing" @refresherrefresh="onRefresh">
      <!-- 顶部概览统计 -->
      <view class="overview-section" v-if="!loading && totalCount > 0">
        <view class="overview-card">
          <view class="ov-row">
            <view class="ov-stat" v-for="s in levelStats" :key="s.level">
              <view class="ov-dot" :style="{ backgroundColor: levelColor(s.level) }"></view>
              <text class="ov-count">{{ s.count }}</text>
              <text class="ov-label">{{ s.label }}</text>
            </view>
          </view>
          <view class="ov-divider"></view>
          <view class="ov-bottom">
            <view class="ov-stat" @click="toggleUnread">
              <text class="ov-count" :style="{ color: filterUnread ? '#007AFF' : '#1C1C1E' }">{{ unreadCount }}</text>
              <text class="ov-label">未读</text>
            </view>
            <view class="ov-stat">
              <text class="ov-count">{{ totalCount }}</text>
              <text class="ov-label">全部</text>
            </view>
          </view>
        </view>
      </view>

      <!-- 筛选标签 -->
      <view class="filter-section" v-if="!loading && totalCount > 0">
        <scroll-view scroll-x class="filter-scroll" :show-scrollbar="false">
          <view class="filter-tabs">
            <view
              v-for="tab in typeTabs"
              :key="tab.value"
              class="filter-chip"
              :class="{ active: filterType === tab.value }"
              @click="setType(tab.value)"
            >
              <text>{{ tab.label }}</text>
            </view>
          </view>
        </scroll-view>
        <view class="filter-action" v-if="hasUnread">
          <text class="read-all-btn" @click="markAllRead">全部已读</text>
        </view>
      </view>

      <!-- 列表区 -->
      <view class="list-section">
        <view v-if="loading && alertList.length === 0" class="skeleton-wrap">
          <uv-skeleton :loading="true" :rows="5" border-radius="24rpx" />
        </view>

        <view v-else-if="alertList.length === 0 && !loading" class="empty-wrap">
          <view class="empty-icon-bg">
            <uv-icon class="empty-icon" name="checkmark-circle-fill" color="#34C759" :size="96" />
          </view>
          <text class="empty-title">一切正常</text>
          <text class="empty-desc">暂无预警记录，系统运行良好</text>
        </view>

        <view v-else class="alert-list">
          <view
            v-for="item in alertList"
            :key="item.id"
            class="alert-item"
            :class="{ unread: !item.is_read }"
            @click="goDetail(item)"
          >
            <!-- 左侧色条 -->
            <view class="item-accent" :style="{ backgroundColor: levelColor(item.level) }"></view>

            <view class="item-content">
              <view class="item-top">
                <view class="item-type-row">
                  <text class="item-type-name">{{ typeLabel(item.type) }}</text>
                  <view class="item-level-pill" :style="{ color: levelColor(item.level), backgroundColor: levelColorAlpha(item.level) }">
                    {{ levelLabel(item.level) }}
                  </view>
                </view>
                <text class="item-time">{{ formatTime(item.created_at) }}</text>
              </view>

              <view class="item-middle">
                <view class="item-value-block">
                  <text class="item-value" :style="{ color: levelColor(item.level) }">{{ item.trigger_value }}</text>
                  <text class="item-unit">{{ item.unit || '' }}</text>
                </view>
                <view class="item-threshold">
                  阈值 {{ item.threshold }}{{ item.unit || '' }}
                </view>
              </view>

              <view class="item-bottom">
                <view class="item-device">
                  <uv-icon class="item-device-icon" name="server-fill" color="#AEAEB2" :size="14" />
                  <text class="item-device-text">{{ item.device_name || item.device_id }}</text>
                </view>
                <view class="item-unread-dot" v-if="!item.is_read"></view>
              </view>
            </view>
          </view>

          <view class="load-more-section">
            <uv-load-more :status="loadStatus" @loadmore="loadMore" />
          </view>
        </view>
      </view>

      <view class="safe-area-bottom"></view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onPullDownRefresh, onReachBottom, onShow } from '@dcloudio/uni-app'
import { getAlerts, markAlertRead, getUnreadCount, markAllAlertsRead } from '@/api/alert'
import { useUserStore } from '@/store'
import { ALERT_TYPE_LABEL, ALERT_LEVEL_COLOR, PAGE_SIZE } from '@/utils/constants'

const TYPE_TABS = [
  { label: '全部', value: '' },
  { label: '过压', value: 'overvoltage' },
  { label: '欠压', value: 'undervoltage' },
  { label: '过流', value: 'overcurrent' },
  { label: '温度', value: 'temperature' },
  { label: '内阻', value: 'resistance' },
  { label: '纹波', value: 'ripple' },
  { label: '温升', value: 'temp_rise' },
]

const LEVEL_LABEL = { high: '高危', medium: '中危', low: '低危' }

const userStore = useUserStore()
const alertList = ref([])
const loading = ref(false)
const refreshing = ref(false)
const page = ref(1)
const totalCount = ref(0)
const hasMore = ref(false)
const filterType = ref('')
const filterUnread = ref(false)
const unreadCount = ref(0)

const typeTabs = ref(TYPE_TABS)

const loadStatus = computed(() => {
  if (loading.value && alertList.value.length > 0) return 'loading'
  return hasMore.value ? 'loadmore' : 'nomore'
})

const hasUnread = computed(() => unreadCount.value > 0)

const levelStats = computed(() => {
  const counts = { high: 0, medium: 0, low: 0 }
  alertList.value.forEach(a => { if (counts[a.level] != null) counts[a.level]++ })
  return [
    { level: 'high',   label: '高危', count: counts.high },
    { level: 'medium', label: '中危', count: counts.medium },
    { level: 'low',    label: '低危', count: counts.low },
  ].filter(s => s.count > 0)
})

const fetchUnread = async () => {
  try {
    const res = await getUnreadCount()
    unreadCount.value = res?.count ?? 0
    userStore.updateUnreadCount(unreadCount.value)
  } catch (e) {}
}

const reload = async () => {
  page.value = 1
  alertList.value = []
  loading.value = true
  await fetchPage()
  await fetchUnread()
  loading.value = false
}

const fetchPage = async () => {
  const params = { page: page.value, page_size: PAGE_SIZE }
  if (filterType.value) params.type = filterType.value
  if (filterUnread.value) params.is_read = false

  try {
    const res = await getAlerts(params)
    const items = res.items || []
    const total = res.total ?? items.length
    totalCount.value = total
    alertList.value = page.value === 1 ? items : [...alertList.value, ...items]
    hasMore.value = alertList.value.length < total
  } catch (e) {
    uni.showToast({ title: '加载失败', icon: 'none' })
  }
}

const loadMore = async () => {
  if (loading.value || !hasMore.value) return
  loading.value = true
  try {
    page.value++
    await fetchPage()
  } finally {
    loading.value = false
  }
}

const onRefresh = () => {
  refreshing.value = true
  reload().finally(() => { refreshing.value = false })
}

const setType = (val) => {
  filterType.value = val
  reload()
}

const toggleUnread = () => {
  filterUnread.value = !filterUnread.value
  reload()
}

const goDetail = async (item) => {
  if (!item.is_read) {
    try {
      await markAlertRead(item.id)
      item.is_read = true
      unreadCount.value = Math.max(0, unreadCount.value - 1)
      userStore.updateUnreadCount?.(unreadCount.value)
    } catch (e) {}
  }
  uni.navigateTo({ url: `/pages/alert/detail?id=${item.id}` })
}

const markAllRead = async () => {
  uni.showLoading({ title: '处理中' })
  try {
    await markAllAlertsRead()
    alertList.value.forEach(a => { a.is_read = true })
    unreadCount.value = 0
    userStore.updateUnreadCount?.(0)
    uni.showToast({ title: '已全部设为已读', icon: 'success' })
  } catch (e) {
    uni.showToast({ title: '操作失败', icon: 'none' })
  } finally {
    uni.hideLoading()
  }
}

const typeLabel = (type) => ALERT_TYPE_LABEL[type] || type
const levelColor = (level) => ALERT_LEVEL_COLOR[level] || '#8E8E93'
const levelColorAlpha = (level) => {
  const colors = { high: 'rgba(255, 59, 48, 0.1)', medium: 'rgba(255, 149, 0, 0.1)', low: 'rgba(0, 122, 255, 0.1)' }
  return colors[level] || 'rgba(142, 142, 147, 0.1)'
}
const levelLabel = (level) => LEVEL_LABEL[level] || level

const formatTime = (ts) => {
  if (!ts) return ''
  // 兼容秒级时间戳、毫秒级时间戳和 ISO 字符串
  let d
  if (typeof ts === 'number') {
    d = new Date(ts > 1e12 ? ts : ts * 1000)  // 大于1e12说明已是毫秒
  } else {
    d = new Date(ts)
  }
  if (isNaN(d.getTime())) return ''
  const now = new Date()
  const diff = now - d
  const diffMinutes = Math.floor(diff / 60000)
  const diffHours = Math.floor(diff / 3600000)
  const diffDays = Math.floor(diff / 86400000)

  if (diffMinutes < 1) return '刚刚'
  if (diffMinutes < 60) return `${diffMinutes}分钟前`
  if (diffHours < 24) return `${diffHours}小时前`
  if (diffDays === 1) return `昨天 ${d.getHours()}:${String(d.getMinutes()).padStart(2,'0')}`
  if (diffDays < 7) return `${diffDays}天前`
  return `${d.getMonth()+1}/${d.getDate()} ${d.getHours()}:${String(d.getMinutes()).padStart(2,'0')}`
}

onShow(() => {
  reload()
})

onReachBottom(() => {
  loadMore()
})

onPullDownRefresh(async () => {
  await reload()
  uni.stopPullDownRefresh()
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

/* ====== 概览统计 ====== */
.overview-section {
  padding: 24rpx 32rpx 0;
}

.overview-card {
  background: #fff;
  border-radius: 28rpx;
  padding: 28rpx 32rpx;
  box-shadow: 0 2rpx 16rpx rgba(0,0,0,0.04);
}

.ov-row {
  display: flex;
  justify-content: space-around;
}

.ov-stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
  min-width: 80rpx;

  .ov-dot {
    width: 16rpx;
    height: 16rpx;
    border-radius: 50%;
    margin-bottom: 4rpx;
  }

  .ov-count {
    font-size: 40rpx;
    font-weight: 700;
    color: #1C1C1E;
    line-height: 1.1;
  }

  .ov-label {
    font-size: 22rpx;
    color: #8E8E93;
    font-weight: 500;
  }
}

.ov-divider {
  height: 1rpx;
  background: #F2F2F7;
  margin: 24rpx 0;
}

.ov-bottom {
  display: flex;
  justify-content: space-around;
}

/* ====== 筛选栏 ====== */
.filter-section {
  padding: 24rpx 0 8rpx;
  position: sticky;
  z-index: 10;
  background: #F2F2F7;
}

.filter-scroll {
  width: 100%;
  white-space: nowrap;

  .filter-tabs {
    display: inline-flex;
    padding: 0 32rpx;
    gap: 16rpx;
  }

  .filter-chip {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 14rpx 28rpx;
    background: rgba(255,255,255,0.85);
    border-radius: 200rpx;
    font-size: 26rpx;
    color: #3A3A3C;
    border: 1rpx solid rgba(0,0,0,0.04);
    font-weight: 500;
    transition: all 0.25s ease;

    &.active {
      background: #1C1C1E;
      color: #fff;
      border-color: #1C1C1E;
      box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.12);
    }
  }
}

.filter-action {
  padding: 12rpx 32rpx 0;
  display: flex;
  justify-content: flex-end;

  .read-all-btn {
    font-size: 24rpx;
    color: #007AFF;
    font-weight: 600;
  }
}

/* ====== 列表区 ====== */
.list-section {
  padding: 16rpx 32rpx;
}

.skeleton-wrap {
  background: #fff;
  border-radius: 28rpx;
  padding: 32rpx;
}

.empty-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 160rpx;

  .empty-icon-bg {
    width: 160rpx;
    height: 160rpx;
    background: rgba(52, 199, 89, 0.1);
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 32rpx;

    .empty-icon {
      font-size: 80rpx;
      color: #34C759;
      font-weight: bold;
    }
  }

  .empty-title {
    font-size: 36rpx;
    font-weight: 700;
    color: #1C1C1E;
    margin-bottom: 8rpx;
  }

  .empty-desc {
    font-size: 28rpx;
    color: #8E8E93;
  }
}

.alert-list {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

/* ====== 预警卡片 ====== */
.alert-item {
  background: #fff;
  border-radius: 24rpx;
  display: flex;
  overflow: hidden;
  box-shadow: 0 2rpx 12rpx rgba(0,0,0,0.03);
  transition: transform 0.15s ease;

  &:active {
    transform: scale(0.985);
  }

  &.unread {
    background: #FAFBFF;
    box-shadow: 0 2rpx 16rpx rgba(0, 122, 255, 0.08);
  }
}

.item-accent {
  width: 8rpx;
  flex-shrink: 0;
  border-radius: 8rpx 0 0 8rpx;
}

.item-content {
  flex: 1;
  padding: 24rpx 28rpx;
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  min-width: 0;
}

.item-top {
  display: flex;
  justify-content: space-between;
  align-items: center;

  .item-type-row {
    display: flex;
    align-items: center;
    gap: 12rpx;

    .item-type-name {
      font-size: 30rpx;
      font-weight: 700;
      color: #1C1C1E;
    }

    .item-level-pill {
      padding: 4rpx 14rpx;
      border-radius: 8rpx;
      font-size: 20rpx;
      font-weight: 700;
      letter-spacing: 0.5rpx;
    }
  }

  .item-time {
    font-size: 24rpx;
    color: #AEAEB2;
    font-weight: 500;
    flex-shrink: 0;
    margin-left: 16rpx;
  }
}

.item-middle {
  display: flex;
  align-items: baseline;
  gap: 20rpx;

  .item-value-block {
    display: flex;
    align-items: baseline;
    gap: 4rpx;

    .item-value {
      font-size: 44rpx;
      font-weight: 800;
      line-height: 1;
    }

    .item-unit {
      font-size: 24rpx;
      color: #AEAEB2;
      font-weight: 500;
    }
  }

  .item-threshold {
    font-size: 24rpx;
    color: #C7C7CC;
    font-weight: 500;
    background: #F2F2F7;
    padding: 4rpx 16rpx;
    border-radius: 100rpx;
  }
}

.item-bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;

  .item-device {
    display: flex;
    align-items: center;
    gap: 6rpx;

    .item-device-icon {
      font-size: 18rpx;
      color: #AEAEB2;
      font-weight: bold;
    }

    .item-device-text {
      font-size: 24rpx;
      color: #AEAEB2;
    }
  }

  .item-unread-dot {
    width: 16rpx;
    height: 16rpx;
    background: #007AFF;
    border-radius: 50%;
    box-shadow: 0 0 0 4rpx rgba(0, 122, 255, 0.15);
  }
}

.load-more-section {
  padding: 24rpx 0;
}

.safe-area-bottom {
  height: calc(env(safe-area-inset-bottom) + 32rpx);
}
</style>
