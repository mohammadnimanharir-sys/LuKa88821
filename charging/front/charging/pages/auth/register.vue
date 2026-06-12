<template>
  <view class="container">
    <view class="auth-header">
      <view class="logo-area">
        <view class="logo-circle">
          <image class="logo-img" src="/static/logo.png" mode="aspectFit" />
        </view>
      </view>
      <text class="title">加入智安充电</text>
      <text class="subtitle">开启智能、安全的充电新生活</text>
    </view>

    <view class="form-section">
      <uv-form :model="form" ref="formRef" :rules="rules" error-type="toast">
        <view class="input-group">
          <uv-form-item prop="nickname" borderBottom>
            <view class="input-row">
              <uv-icon class="input-icon-text" name="edit-pen" color="#8E8E93" :size="20" />
              <uv-input
                v-model="form.nickname"
                placeholder="请输入昵称"
                border="none"
                fontSize="30rpx"
              />
            </view>
          </uv-form-item>

          <uv-form-item prop="phone" borderBottom>
            <view class="input-row">
              <uv-icon class="input-icon-text" name="phone-fill" color="#8E8E93" :size="20" />
              <uv-input
                v-model="form.phone"
                placeholder="请输入手机号"
                border="none"
                type="number"
                maxlength="11"
                fontSize="30rpx"
              />
            </view>
          </uv-form-item>

          <uv-form-item prop="password" borderBottom>
            <view class="input-row">
              <uv-icon class="input-icon-text" name="lock-fill" color="#8E8E93" :size="20" />
              <uv-input
                v-model="form.password"
                placeholder="请设置密码（至少6位）"
                border="none"
                type="password"
                fontSize="30rpx"
              />
            </view>
          </uv-form-item>

          <uv-form-item prop="confirmPassword" borderBottom>
            <view class="input-row">
              <uv-icon class="input-icon-text" name="lock-fill" color="#8E8E93" :size="20" />
              <uv-input
                v-model="form.confirmPassword"
                placeholder="请再次输入密码"
                border="none"
                type="password"
                fontSize="30rpx"
              />
            </view>
          </uv-form-item>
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
        text="注册"
        color="linear-gradient(to right, #007AFF, #0056b3)"
        :loading="loading"
        customStyle="height: 100rpx; border-radius: 28rpx; font-weight: 600; font-size: 32rpx; margin-top: 40rpx; box-shadow: 0 10rpx 30rpx rgba(0,122,255,0.3);"
        @click="handleRegister"
      />

      <view class="auth-footer">
        <text class="footer-text">已有账号？</text>
        <text class="login-link" @click="goLogin">立即登录</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useUserStore } from '@/store'

const userStore = useUserStore()
const formRef = ref(null)

const agreed = ref(false)
const form = reactive({ nickname: '', phone: '', password: '', confirmPassword: '' })
const loading = ref(false)

const rules = {
  nickname: [{ required: true, message: '请输入昵称', trigger: ['blur', 'change'] }],
  phone: [
    { required: true, message: '请输入手机号', trigger: ['blur', 'change'] },
    { pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: ['blur', 'change'] }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: ['blur', 'change'] },
    { min: 6, message: '密码不能少于 6 位', trigger: ['blur', 'change'] }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入密码', trigger: ['blur', 'change'] },
    {
      validator: (rule, value, callback) => {
        if (value !== form.password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: ['blur', 'change']
    }
  ]
}

const handleRegister = async () => {
  if (!agreed.value) {
    uni.showToast({ title: '请先阅读并同意用户协议', icon: 'none' })
    return
  }
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    await userStore.registerWithPassword(form.phone, form.nickname, form.password)
    uni.showToast({ title: '注册成功', icon: 'success' })
    setTimeout(() => uni.reLaunch({ url: '/pages/index/index' }), 1000)
  } catch (e) {
  } finally {
    loading.value = false
  }
}

const goProtocol = (type) => uni.navigateTo({ url: `/pages/common/protocol?type=${type}` })
const goLogin = () => uni.navigateBack()
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
  display: flex;
  flex-direction: column;
}

.auth-header {
  padding: 100rpx 60rpx 40rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  animation: fadeInDown 0.8s ease-out;

  .logo-area {
    margin-bottom: 30rpx;

    .logo-circle {
      width: 130rpx;
      height: 130rpx;
      background-color: #fff;
      border-radius: 40rpx;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 12rpx 30rpx rgba(0,0,0,0.05);

      .logo-img {
        width: 92rpx;
        height: 92rpx;
      }
    }
  }

  .title {
    font-size: 44rpx;
    font-weight: 700;
    color: #1C1C1E;
    margin-bottom: 12rpx;
  }

  .subtitle {
    font-size: 26rpx;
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
    font-weight: 700;
    margin-right: 20rpx;
    width: 40rpx;
    text-align: center;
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
    }
  }

  .agreement-text {
    font-size: 24rpx;
    color: #8E8E93;

    .link {
      color: #007AFF;
    }
  }
}

.auth-footer {
  margin-top: 40rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8rpx;

  .footer-text {
    font-size: 26rpx;
    color: #8E8E93;
  }

  .login-link {
    font-size: 26rpx;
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
