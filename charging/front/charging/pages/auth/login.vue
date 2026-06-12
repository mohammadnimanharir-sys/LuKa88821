<template>
  <view class="container">
    <view class="auth-header">
      <view class="logo-area">
        <view class="logo-circle">
          <image class="logo-img" src="/static/奶龙logo.png" mode="aspectFit" />
        </view>
      </view>
      <text class="title">智安充电卫士</text>
      <text class="subtitle">让充电更智能，更安全</text>
    </view>

    <view class="form-section">
      <uv-form :model="form" ref="formRef" :rules="rules" error-type="toast">
        <view class="input-group">
          <uv-form-item prop="phone" borderBottom>
            <view class="input-row">
              <uv-icon class="input-icon-text" name="phone-fill" color="#8E8E93" :size="20" />
              <uv-input
                v-model="form.phone"
                placeholder="请输入手机号"
                border="none"
                type="number"
                maxlength="11"
                fontSize="32rpx"
              />
            </view>
          </uv-form-item>

          <uv-form-item prop="password" borderBottom>
            <view class="password-row">
              <view class="input-row" style="flex: 1;">
                <uv-icon class="input-icon-text" name="lock-fill" color="#8E8E93" :size="20" />
                <uv-input
                  v-model="form.password"
                  placeholder="请输入密码"
                  border="none"
                  :password="!showPassword"
                  fontSize="32rpx"
                />
              </view>
              <uv-icon
                class="eye-icon-text"
                :name="showPassword ? 'eye' : 'eye-off'"
                color="#8E8E93"
                :size="20"
                @click="showPassword = !showPassword"
              />
            </view>
          </uv-form-item>
        </view>
        <view class="form-options">
          <view class="forgot-pwd" @click="handleForgotPwd">忘记密码？</view>
        </view>
      </uv-form>

      <view class="agreement-section">
        <view class="checkbox-wrap" @click="agreed = !agreed">
          <view class="custom-checkbox" :class="{ checked: agreed }">
            <uv-icon v-if="agreed" class="check-icon-text" name="checkmark" color="#fff" :size="14" />
          </view>
        </view>
        <view class="agreement-text">
          我已阅读并同意 <text class="link" @click.stop="goProtocol('user')">《用户协议》</text>与<text class="link" @click.stop="goProtocol('privacy')">《隐私政策》</text>
        </view>
      </view>

      <uv-button
        text="登录"
        color="linear-gradient(to right, #007AFF, #0056b3)"
        :loading="loading"
        customStyle="height: 100rpx; border-radius: 28rpx; font-weight: 600; font-size: 32rpx; margin-top: 40rpx; box-shadow: 0 10rpx 30rpx rgba(0,122,255,0.3);"
        @click="handleLogin"
      />

      <view class="divider">
        <view class="divider-line" />
        <text class="divider-text">其他登录方式</text>
        <view class="divider-line" />
      </view>

      <view class="wechat-login" @click="handleWechatLogin">
        <image class="wechat-icon" src="/static/logo.png" mode="aspectFit" />
        <text class="wechat-text">微信登录</text>
      </view>

      <view class="auth-footer">
        <text class="footer-text">没有账号？</text>
        <text class="register-link" @click="goRegister">立即注册</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useUserStore } from '@/store'

const userStore = useUserStore()
const formRef = ref(null)

const showPassword = ref(false)
const agreed = ref(false)
const form = reactive({ phone: '', password: '' })
const loading = ref(false)
const wxLoading = ref(false)

const rules = {
  phone: [
    { required: true, message: '请输入手机号', trigger: ['blur', 'change'] },
    { pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: ['blur', 'change'] }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: ['blur', 'change'] },
    { min: 6, message: '密码不能少于 6 位', trigger: ['blur', 'change'] }
  ]
}

const checkAgreement = () => {
  if (!agreed.value) {
    uni.showToast({ title: '请先阅读并同意用户协议', icon: 'none' })
    return false
  }
  return true
}

const afterLogin = () => {
  uni.showToast({ title: '登录成功', icon: 'success' })
  setTimeout(() => uni.reLaunch({ url: '/pages/index/index' }), 1000)
}

const handleLogin = async () => {
  if (!checkAgreement()) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    await userStore.loginWithPassword(form.phone, form.password)
    afterLogin()
  } catch (e) {
  } finally {
    loading.value = false
  }
}

const handleWechatLogin = () => {
  if (!checkAgreement()) return
  if (wxLoading.value) return
  wxLoading.value = true

  uni.login({
    provider: 'weixin',
    success: async (res) => {
      try {
        await userStore.loginWithWechat(res.code)
        afterLogin()
      } catch (e) {
      } finally {
        wxLoading.value = false
      }
    },
    fail: () => {
      uni.showToast({ title: '微信授权失败', icon: 'none' })
      wxLoading.value = false
    }
  })
}

const handleForgotPwd = () => uni.navigateTo({ url: '/pages/auth/forgot' })
const goProtocol = (type) => uni.navigateTo({ url: `/pages/common/protocol?type=${type}` })
const goRegister = () => uni.navigateTo({ url: '/pages/auth/register' })
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
  display: flex;
  flex-direction: column;
}

.auth-header {
  padding: 120rpx 60rpx 60rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  animation: fadeInDown 0.8s ease-out;

  .logo-area {
    margin-bottom: 40rpx;

    .logo-circle {
      width: 140rpx;
      height: 140rpx;
      background-color: #fff;
      border-radius: 40rpx;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 12rpx 30rpx rgba(0,0,0,0.05);

      .logo-img {
        width: 96rpx;
        height: 96rpx;
      }
    }
  }

  .title {
    font-size: 52rpx;
    font-weight: 700;
    color: #1C1C1E;
    margin-bottom: 12rpx;
  }

  .subtitle {
    font-size: 30rpx;
    color: #8E8E93;
    font-weight: 500;
  }
}

.form-section {
  flex: 1;
  background-color: #fff;
  border-top-left-radius: 60rpx;
  border-top-right-radius: 60rpx;
  padding: 60rpx;
  box-shadow: 0 -10rpx 30rpx rgba(0,0,0,0.02);
  animation: fadeInUp 0.8s ease-out;
}

.input-group {
  display: flex;
  flex-direction: column;
  gap: 10rpx;
}

.input-row {
  display: flex;
  align-items: center;
  width: 100%;

  .input-icon-text {
    font-size: 28rpx;
    color: #8E8E93;
    font-weight: bold;
    margin-right: 20rpx;
    width: 36rpx;
    text-align: center;
  }
}

.password-row {
  display: flex;
  align-items: center;
  width: 100%;

  .eye-icon-text {
    font-size: 28rpx;
    color: #C7C7CC;
    font-weight: bold;
    padding: 10rpx;
  }
}

.form-options {
  display: flex;
  justify-content: flex-end;
  margin-top: 20rpx;

  .forgot-pwd {
    font-size: 28rpx;
    color: #8E8E93;
  }
}

.agreement-section {
  display: flex;
  align-items: center;
  margin-top: 40rpx;
  padding: 0 10rpx;

  .checkbox-wrap {
    padding: 10rpx;
    margin-right: 10rpx;

    .custom-checkbox {
      width: 32rpx;
      height: 32rpx;
      border: 2rpx solid #C7C7CC;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: all 0.2s;

      &.checked {
        background-color: #007AFF;
        border-color: #007AFF;
      }

      .check-icon-text {
        font-size: 20rpx;
        color: #fff;
        font-weight: bold;
      }
    }
  }

  .agreement-text {
    font-size: 26rpx;
    color: #8E8E93;

    .link {
      color: #007AFF;
    }
  }
}

.divider {
  display: flex;
  align-items: center;
  margin: 60rpx 0 40rpx;
  gap: 20rpx;

  .divider-line {
    flex: 1;
    height: 1rpx;
    background-color: #E5E5EA;
  }

  .divider-text {
    font-size: 26rpx;
    color: #AEAEB2;
    white-space: nowrap;
  }
}

.wechat-login {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16rpx;

  .wechat-icon {
    width: 100rpx;
    height: 100rpx;
    background-color: #07C160;
    border-radius: 50%;
    padding: 20rpx;
    box-sizing: border-box;
  }

  .wechat-text {
    font-size: 26rpx;
    color: #8E8E93;
  }
}

.auth-footer {
  margin-top: 60rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8rpx;

  .footer-text {
    font-size: 28rpx;
    color: #8E8E93;
  }

  .register-link {
    font-size: 28rpx;
    color: #007AFF;
    font-weight: 600;
  }
}

@keyframes fadeInDown {
  from { opacity: 0; transform: translateY(-20rpx); }
  to   { opacity: 1; transform: translateY(0); }
}

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(40rpx); }
  to   { opacity: 1; transform: translateY(0); }
}
</style>
