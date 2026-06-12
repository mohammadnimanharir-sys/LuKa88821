<template>
  <view class="container">
    <!-- 自定义导航栏 -->
    <uv-navbar 
      title="绑定设备" 
      :fixed="true" 
      :placeholder="true"
      bg-color="#F2F2F7"
      title-style="font-weight: bold; color: #1C1C1E;"
      autoBack
    />

    <scroll-view scroll-y class="scroll-content">
      <!-- 扫描区域 -->
      <view class="hero-section">
        <view class="scan-card" @click="scanQR">
          <view class="scan-glow"></view>
          <view class="scan-content">
            <view class="icon-box">
              <uv-icon class="scan-icon-text" name="scan" color="#fff" :size="56" />
            </view>
            <text class="scan-title">扫描二维码</text>
            <text class="scan-subtitle">扫描设备上的二维码快速绑定</text>
          </view>
        </view>
      </view>

      <!-- 手动输入 -->
      <view class="input-section">
        <view class="section-title">手动输入</view>
        <view class="manual-card">
          <view class="input-group">
            <text class="input-label">设备编号后缀</text>
            <view class="input-wrapper">
              <text class="prefix">...Charger_</text>
              <uv-input
                v-model="deviceSuffix"
                placeholder="如 001"
                border="none"
                placeholder-style="color: #C7C7CC"
                :custom-style="{ fontSize: '32rpx', fontWeight: '600', color: '#1C1C1E' }"
              />
            </view>
          </view>
          
          <view class="action-btn-wrap">
            <uv-button
              type="primary"
              :loading="binding"
              :disabled="!deviceSuffix.trim()"
              @click="handleBind"
              class="bind-btn"
              shape="circle"
              color="linear-gradient(135deg, #007AFF, #0056B3)"
              :custom-style="{ height: '100rpx', fontSize: '32rpx', fontWeight: '700' }"
            >
              立即绑定
            </uv-button>
          </view>
        </view>
      </view>

      <!-- 绑定说明 -->
      <view class="tips-section">
        <view class="section-title">绑定说明</view>
        <view class="tips-card">
          <view class="tips-item" v-for="(tip, index) in tips" :key="index">
            <view class="tip-num">{{ index + 1 }}</view>
            <text class="tip-text">{{ tip }}</text>
          </view>
        </view>
      </view>
      
      <view class="safe-area-inset-bottom"></view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { useDeviceStore } from '@/store'

const DEVICE_PREFIX = '69e0e3c5c00ccb6d4b4c7dba_WS63_Charger_'

const deviceSuffix = ref('')
const binding = ref(false)
const tips = [
  '扫描智能插头 (WS63) 上的二维码，或手动输入编号后缀 (如 001)',
  '确认设备已通电并联网',
  '每台设备只能绑定一位车主'
]

const buildFullId = (input) => {
  const s = input.trim()
  return s.startsWith(DEVICE_PREFIX) ? s : DEVICE_PREFIX + s
}

const scanQR = () => {
  uni.scanCode({
    scanType: ['qrCode'],
    success: (res) => {
      const raw = res.result
      const match = raw.match(/device_id=([^&]+)/)
      const fullId = match ? match[1] : raw
      deviceSuffix.value = fullId.startsWith(DEVICE_PREFIX)
        ? fullId.slice(DEVICE_PREFIX.length)
        : fullId
      handleBind()
    },
    fail: (err) => {
      if (err.errMsg && err.errMsg.includes('cancel')) return
      uni.showToast({ title: '扫码失败，请手动输入', icon: 'none' })
    }
  })
}

const handleBind = async () => {
  const suffix = deviceSuffix.value.trim()
  if (!suffix) return
  binding.value = true
  try {
    await useDeviceStore().bindDevice(buildFullId(suffix))
    uni.showToast({ title: '绑定成功', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 1500)
  } catch (e) {
    uni.showToast({ title: e.message || '绑定失败', icon: 'none' })
  } finally {
    binding.value = false
  }
}
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
}

.scroll-content {
  height: calc(100vh - 88rpx);
}

.hero-section {
  padding: 40rpx;
}

.scan-card {
  height: 400rpx;
  background: linear-gradient(135deg, #1C1C1E, #3A3A3C);
  border-radius: 48rpx;
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 20rpx 40rpx rgba(0,0,0,0.15);
  transition: transform 0.2s;

  &:active {
    transform: scale(0.98);
  }

  .scan-glow {
    position: absolute;
    top: -50%;
    right: -20%;
    width: 400rpx;
    height: 400rpx;
    background: radial-gradient(circle, rgba(0,122,255,0.2) 0%, transparent 70%);
    pointer-events: none;
  }

  .scan-content {
    position: relative;
    z-index: 1;
    display: flex;
    flex-direction: column;
    align-items: center;

    .icon-box {
      width: 140rpx;
      height: 140rpx;
      background-color: rgba(255,255,255,0.1);
      border-radius: 40rpx;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-bottom: 30rpx;
      backdrop-filter: blur(10px);
      border: 1rpx solid rgba(255,255,255,0.1);

      .scan-icon-text {
        font-size: 80rpx;
        font-weight: 700;
        color: #fff;
      }
    }

    .scan-title {
      font-size: 36rpx;
      font-weight: 700;
      color: #fff;
      margin-bottom: 12rpx;
    }

    .scan-subtitle {
      font-size: 24rpx;
      color: rgba(255,255,255,0.5);
      font-weight: 500;
    }
  }
}

.input-section, .tips-section {
  padding: 0 40rpx;
  margin-bottom: 40rpx;
}

.section-title {
  font-size: 32rpx;
  font-weight: 700;
  color: #1C1C1E;
  margin-bottom: 24rpx;
  padding-left: 10rpx;
}

.manual-card {
  background-color: #fff;
  border-radius: 40rpx;
  padding: 40rpx;
  box-shadow: 0 4rpx 16rpx rgba(0,0,0,0.02);

  .input-group {
    margin-bottom: 40rpx;

    .input-label {
      font-size: 24rpx;
      color: #8E8E93;
      font-weight: 600;
      margin-bottom: 16rpx;
      display: block;
    }

    .input-wrapper {
      display: flex;
      align-items: center;
      background-color: #F2F2F7;
      border-radius: 24rpx;
      padding: 0 24rpx;
      height: 100rpx;

      .prefix {
        font-size: 28rpx;
        color: #8E8E93;
        font-weight: 500;
        margin-right: 8rpx;
      }
    }
  }

  .action-btn-wrap {
    width: 100%;
  }
}

.tips-card {
  background-color: rgba(0, 122, 255, 0.05);
  border-radius: 40rpx;
  padding: 40rpx;
  display: flex;
  flex-direction: column;
  gap: 24rpx;

  .tips-item {
    display: flex;
    align-items: flex-start;
    gap: 20rpx;

    .tip-num {
      width: 36rpx;
      height: 36rpx;
      background-color: #007AFF;
      color: #fff;
      border-radius: 50%;
      font-size: 20rpx;
      font-weight: 700;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      margin-top: 4rpx;
    }

    .tip-text {
      font-size: 26rpx;
      color: #3A3A3C;
      line-height: 1.6;
      font-weight: 500;
    }
  }
}

.safe-area-inset-bottom {
  height: env(safe-area-inset-bottom);
  padding-bottom: 40rpx;
}
</style>
