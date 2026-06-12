<template>
  <view class="control-section">
    <view class="section-header">
      <text class="section-title">远程控制</text>
      <text class="section-desc">指令下发后设备约需 10~15 秒执行</text>
    </view>

    <!-- 按钮组：三个按钮各自有独立覆盖层，任意一个加载时全部同步动画 -->
    <view class="control-grid">
      <!-- 切断 -->
      <view class="control-item-wrap">
        <transition name="fade">
          <view v-if="showSuccessOverlay && lastAction === 'cutoff'" class="item-overlay success-overlay">
            <view class="success-anim">
              <view class="success-ripple"></view>
              <view class="success-ripple delay1"></view>
              <view class="success-icon-wrap">
                <text class="success-check">✓</text>
              </view>
              <text class="success-label">切断成功</text>
            </view>
          </view>
          <view v-else-if="ctrlLoading" class="item-overlay">
            <view class="mini-spinner">
              <view class="pulse-ring"></view>
              <view class="pulse-ring delay1"></view>
              <view class="pulse-dot"></view>
              <text class="item-label">{{ ctrlLoading === 'cutoff' ? activeBtnLabel : inactiveBtnLabel }}</text>
            </view>
          </view>
        </transition>
        <view class="control-item" @click="handleCutoff">
          <view class="icon-wrap bg-red">
            <uv-icon name="pause-circle-fill" color="#fff" size="56" />
          </view>
          <text class="control-label">切断充电</text>
        </view>
      </view>

      <!-- 恢复 -->
      <view class="control-item-wrap">
        <transition name="fade">
          <view v-if="showSuccessOverlay && lastAction === 'resume'" class="item-overlay success-overlay">
            <view class="success-anim">
              <view class="success-ripple"></view>
              <view class="success-ripple delay1"></view>
              <view class="success-icon-wrap">
                <text class="success-check">✓</text>
              </view>
              <text class="success-label">恢复成功</text>
            </view>
          </view>
          <view v-else-if="ctrlLoading" class="item-overlay">
            <view class="mini-spinner">
              <view class="pulse-ring"></view>
              <view class="pulse-ring delay1"></view>
              <view class="pulse-dot"></view>
              <text class="item-label">{{ ctrlLoading === 'resume' ? activeBtnLabel : inactiveBtnLabel }}</text>
            </view>
          </view>
        </transition>
        <view class="control-item" @click="handleResume">
          <view class="icon-wrap bg-green">
            <uv-icon name="play-circle-fill" color="#fff" size="56" />
          </view>
          <text class="control-label">恢复充电</text>
        </view>
      </view>

      <!-- 复位 -->
      <view class="control-item-wrap">
        <transition name="fade">
          <view v-if="showSuccessOverlay && lastAction === 'reset'" class="item-overlay success-overlay">
            <view class="success-anim">
              <view class="success-ripple"></view>
              <view class="success-ripple delay1"></view>
              <view class="success-icon-wrap">
                <text class="success-check">✓</text>
              </view>
              <text class="success-label">复位成功</text>
            </view>
          </view>
          <view v-else-if="ctrlLoading" class="item-overlay">
            <view class="mini-spinner">
              <view class="pulse-ring"></view>
              <view class="pulse-ring delay1"></view>
              <view class="pulse-dot"></view>
              <text class="item-label">{{ ctrlLoading === 'reset' ? activeBtnLabel : inactiveBtnLabel }}</text>
            </view>
          </view>
        </transition>
        <view class="control-item" @click="handleReset">
          <view class="icon-wrap bg-orange">
            <uv-icon name="reload" color="#fff" size="52" />
          </view>
          <text class="control-label">设备复位</text>
        </view>
      </view>
    </view>

    <view class="warning-box">
      <uv-icon class="warning-icon-text" name="info-circle" color="#8E8E93" :size="16" />
      <text class="warning-text">如遇紧急情况，请优先通过物理开关断电</text>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  deviceId:    { type: String, required: true },
  ctrlLoading: { type: String, default: '' },   // 非空表示指令进行中
  ctrlResult:  { type: String, default: '' },   // 'success' | 'fail' | ''
})
const emit = defineEmits(['control'])

// 记录最后一次操作的 action，用于成功动画定向显示
const lastAction = ref('')
// 控制成功动画覆盖层的显示
const showSuccessOverlay = ref(false)
let successTimer = null

// 活跃按钮显示自身动作名；非活跃按钮显示当前正在执行的动作名
const activeBtnLabel = computed(() => {
  const m = { cutoff: '正在切断充电...', resume: '正在恢复充电...', reset: '正在复位设备...' }
  return m[props.ctrlLoading] || ''
})
const inactiveBtnLabel = computed(() => {
  const m = { cutoff: '切断充电进行中', resume: '恢复充电进行中', reset: '设备复位进行中' }
  return m[props.ctrlLoading] || '执行中'
})

// 监听 ctrlResult，loading 变为空且 ctrlResult=success 时触发成功动画
watch(
  () => [props.ctrlLoading, props.ctrlResult],
  ([loading, result]) => {
    if (!loading && result === 'success' && lastAction.value) {
      triggerSuccessAnim()
    }
  }
)

const triggerSuccessAnim = () => {
  if (successTimer) clearTimeout(successTimer)
  showSuccessOverlay.value = true
  successTimer = setTimeout(() => {
    showSuccessOverlay.value = false
  }, 2000)
}

const handleCutoff = async () => {
  if (props.ctrlLoading || showSuccessOverlay.value) return
  const ok = await _confirm('确认切断充电？', '此操作将立即切断电源输出')
  if (!ok) return
  lastAction.value = 'cutoff'
  emit('control', { action: 'cutoff' })
}
const handleResume = async () => {
  if (props.ctrlLoading || showSuccessOverlay.value) return
  const ok = await _confirm('确认恢复充电？', '将重新尝试开启电源输出')
  if (!ok) return
  lastAction.value = 'resume'
  emit('control', { action: 'resume' })
}
const handleReset = async () => {
  if (props.ctrlLoading || showSuccessOverlay.value) return
  const ok = await _confirm('确认重启设备？', '设备将执行软重启，连接会短暂中断')
  if (!ok) return
  lastAction.value = 'reset'
  emit('control', { action: 'reset' })
}

defineExpose({})

const _confirm = (title, content) => new Promise(resolve => {
  uni.showModal({
    title,
    content,
    confirmColor: '#FF3B30',
    cancelColor: '#8E8E93',
    success: ({ confirm }) => resolve(confirm)
  })
})
</script>

<style lang="scss" scoped>
.control-section {
  background-color: #fff;
  border-radius: 32rpx;
  padding: 32rpx;
  margin-top: 24rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.04);
  position: relative;
  overflow: hidden;
}

.section-header {
  margin-bottom: 40rpx;

  .section-title {
    font-size: 30rpx;
    font-weight: 700;
    color: #1C1C1E;
    display: block;
  }

  .section-desc {
    font-size: 22rpx;
    color: #AEAEB2;
    margin-top: 4rpx;
  }
}

/* ---------- 按钮级互斥覆盖层动画 ---------- */
.control-item-wrap { position: relative; flex: 1; }
.item-overlay {
  position: absolute; inset: 0; z-index: 20;
  display: flex; align-items: center; justify-content: center;
  background: rgba(255,255,255,.9);
  backdrop-filter: blur(4px);
  border-radius: 40rpx;
}
.mini-spinner {
  position: relative; width: 100rpx; height: 100rpx;
  display: flex; align-items: center; justify-content: center;
  flex-direction: column;
}
.mini-spinner .pulse-ring {
  position: absolute; width: 80rpx; height: 80rpx;
  border: 5rpx solid rgba(0,122,255,.4);
  border-radius: 50%;
  animation: pulsate 1.8s ease-out infinite;
}
.mini-spinner .pulse-ring.delay1 { animation-delay: .6s; }
.mini-spinner .pulse-dot {
  width: 20rpx; height: 20rpx;
  background: #007AFF; border-radius: 50%;
  box-shadow: 0 0 14rpx rgba(0,122,255,.5);
  animation: throb 1.2s ease-in-out infinite;
}
.mini-spinner .item-label {
  margin-top: 10rpx; font-size: 18rpx; font-weight: 600;
  color: #1C1C1E; text-align: center;
}

/* ---------- 操作成功动画覆盖层 ---------- */
.success-overlay {
  background: rgba(236, 255, 241, 0.95);
  border-radius: 40rpx;
}
.success-anim {
  position: relative;
  width: 110rpx;
  height: 110rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
}
.success-ripple {
  position: absolute;
  width: 90rpx; height: 90rpx;
  border: 5rpx solid rgba(52, 199, 89, 0.5);
  border-radius: 50%;
  animation: successPulsate 1.6s ease-out infinite;
}
.success-ripple.delay1 { animation-delay: 0.5s; }
.success-icon-wrap {
  width: 52rpx; height: 52rpx;
  background: linear-gradient(135deg, #34C759, #28A745);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 6rpx 20rpx rgba(52,199,89,0.4);
  animation: successBounce 0.4s cubic-bezier(0.34,1.56,0.64,1) both;
  .success-check {
    color: #fff;
    font-size: 28rpx;
    font-weight: 700;
    line-height: 1;
  }
}
.success-label {
  margin-top: 14rpx;
  font-size: 20rpx;
  font-weight: 700;
  color: #28A745;
  text-align: center;
}

.fade-enter-active, .fade-leave-active { transition: opacity .25s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

@keyframes pulsate {
  0%   { transform: scale(.8); opacity: 1; }
  100% { transform: scale(1.8); opacity: 0; }
}
@keyframes throb {
  0%, 100% { transform: scale(1); }
  50%       { transform: scale(1.35); }
}
@keyframes successPulsate {
  0%   { transform: scale(.7); opacity: 1; }
  100% { transform: scale(2); opacity: 0; }
}
@keyframes successBounce {
  0%   { transform: scale(0); opacity: 0; }
  100% { transform: scale(1); opacity: 1; }
}

/* 删除旧的大覆盖层残留 */
.ctrl-overlay, .ctrl-spinner, .ctrl-label,
.ctrl-progress-track, .ctrl-progress-bar, .ctrl-hint { display: none; }

.control-grid {
  display: flex;
  justify-content: space-around;
  margin-bottom: 32rpx;
}

.control-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16rpx;

  &:active {
    .icon-wrap { transform: scale(0.92); opacity: 0.8; }
  }
}

.icon-wrap {
  width: 120rpx;
  height: 120rpx;
  border-radius: 40rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  box-shadow: 0 8rpx 20rpx rgba(0,0,0,0.1);

  &.bg-red { background: linear-gradient(135deg, #FF3B30, #D70015); }
  &.bg-green { background: linear-gradient(135deg, #34C759, #28A745); }
  &.bg-orange { background: linear-gradient(135deg, #FF9500, #FF8000); }
}

.control-label {
  font-size: 24rpx;
  color: #1C1C1E;
  font-weight: 600;
}

.warning-box {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  padding: 20rpx;
  background-color: #F2F2F7;
  border-radius: 16rpx;

  .warning-icon-text {
    font-size: 22rpx;
    color: #8E8E93;
    font-weight: 700;
  }

  .warning-text {
    font-size: 22rpx;
    color: #8E8E93;
    font-weight: 500;
  }
}
</style>
