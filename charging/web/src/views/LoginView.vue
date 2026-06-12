<template>
  <div class="login-page">
    <!-- 背景装饰 -->
    <div class="bg-gradient"></div>
    <div class="bg-blur-orb orb-1"></div>
    <div class="bg-blur-orb orb-2"></div>

    <div class="login-container">
      <!-- Logo -->
      <div class="login-logo">
        <div class="logo-icon">
          <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
            <path d="M16 2C8.268 2 2 8.268 2 16s6.268 14 14 14 14-6.268 14-14S23.732 2 16 2z" fill="#0071e3" opacity="0.15"/>
            <path d="M16 6c-1.1 0-2 .9-2 2v8.5l-5.5 5.5c-.8.8-.8 2 0 2.8.4.4.9.6 1.4.6s1-.2 1.4-.6L16 18.8l5.2 5.2c.4.4.9.6 1.4.6s1-.2 1.4-.6c.8-.8.8-2 0-2.8L18 16.5V8c0-1.1-.9-2-2-2z" fill="#0071e3"/>
            <circle cx="16" cy="24" r="2" fill="#34c759"/>
          </svg>
        </div>
        <h1 class="logo-title">智安充电卫士</h1>
        <p class="logo-subtitle">物业管理平台</p>
      </div>

      <!-- 登录卡片 -->
      <div class="login-card apple-card">
        <h2 class="card-title">登录</h2>
        <p class="card-hint">使用物业管理账号登录</p>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          size="large"
          @keyup.enter="handleLogin"
        >
          <el-form-item prop="phone">
            <div class="input-group">
              <span class="input-icon">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <rect x="5" y="2" width="14" height="20" rx="3"/>
                  <line x1="12" y1="18" x2="12" y2="18.01"/>
                </svg>
              </span>
              <el-input
                v-model="form.phone"
                placeholder="手机号"
                :prefix-icon="Phone"
                maxlength="11"
                autocomplete="tel"
              />
            </div>
          </el-form-item>

          <el-form-item prop="password">
            <div class="input-group">
              <span class="input-icon">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
                  <rect x="3" y="11" width="18" height="11" rx="2"/>
                  <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
                </svg>
              </span>
              <el-input
                v-model="form.password"
                type="password"
                placeholder="密码"
                :prefix-icon="Lock"
                show-password
                autocomplete="current-password"
              />
            </div>
          </el-form-item>

          <el-form-item>
            <el-button
              type="primary"
              :loading="loading"
              class="login-btn"
              @click="handleLogin"
            >
              <span v-if="!loading">登录</span>
              <span v-else>登录中…</span>
            </el-button>
          </el-form-item>
        </el-form>
      </div>

      <p class="login-footer">仅限物业管理账号使用</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Phone, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '@/store/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const formRef = ref(null)
const loading = ref(false)
const form = ref({ phone: '', password: '' })

const rules = {
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1\d{10}$/, message: '手机号格式不正确', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码不能少于 6 位', trigger: 'blur' },
  ],
}

async function handleLogin() {
  await formRef.value.validate()
  loading.value = true
  try {
    const user = await auth.login(form.value.phone, form.value.password)
    if (user.role !== 'property') {
      await auth.logout()
      ElMessage.error('该账号不是物业管理账号，无权登录')
      return
    }
    ElMessage.success(`欢迎，${user.nickname || '管理员'}`)
    const redirect = route.query.redirect || '/dashboard'
    // 直接跳，不用 router.replace
    window.location.href = redirect
  } catch (e) {
    // 错误已在 request.js 拦截统一提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
/* ---- 背景 ---- */
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f5f7;
  position: relative;
  overflow: hidden;
}

.bg-gradient {
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, #e8f0fe 0%, #f5f5f7 40%, #fce8f3 100%);
}

.bg-blur-orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.6;
  pointer-events: none;
}

.orb-1 {
  width: 500px;
  height: 500px;
  background: radial-gradient(circle, rgba(0, 113, 227, 0.15), transparent 70%);
  top: -100px;
  right: -100px;
}

.orb-2 {
  width: 400px;
  height: 400px;
  background: radial-gradient(circle, rgba(52, 199, 89, 0.12), transparent 70%);
  bottom: -80px;
  left: -80px;
}

/* ---- 容器 ---- */
.login-container {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 100%;
  max-width: 400px;
  padding: 0 20px;
  animation: fadeInUp 0.6s var(--ease-spring);
}

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(24px); }
  to   { opacity: 1; transform: translateY(0); }
}

/* ---- Logo ---- */
.login-logo {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 32px;
}

.logo-icon {
  width: 64px;
  height: 64px;
  background: white;
  border-radius: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 16px rgba(0, 113, 227, 0.15), 0 1px 3px rgba(0, 0, 0, 0.06);
  margin-bottom: 16px;
}

.logo-title {
  font-size: 24px;
  font-weight: 700;
  color: #1d1d1f;
  letter-spacing: -0.3px;
}

.logo-subtitle {
  font-size: 14px;
  color: #86868b;
  margin-top: 4px;
}

/* ---- 卡片 ---- */
.login-card {
  width: 100%;
  padding: 36px 32px;
  background: rgba(255, 255, 255, 0.72) !important;
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.9) !important;
}

.card-title {
  font-size: 20px;
  font-weight: 700;
  color: #1d1d1f;
  margin-bottom: 6px;
  letter-spacing: -0.2px;
}

.card-hint {
  font-size: 13px;
  color: #86868b;
  margin-bottom: 28px;
}

/* ---- 输入框组 ---- */
.input-group {
  position: relative;
  width: 100%;
}

.input-icon {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: #86868b;
  z-index: 1;
  display: flex;
  align-items: center;
  pointer-events: none;
}

:deep(.el-input__wrapper) {
  padding-left: 38px !important;
  border-radius: 10px !important;
}

/* ---- 登录按钮 ---- */
.login-btn {
  width: 100%;
  height: 44px !important;
  border-radius: 10px !important;
  font-size: 15px !important;
  font-weight: 600 !important;
  letter-spacing: 0.02em !important;
  background: var(--apple-blue) !important;
  border: none !important;
  box-shadow: 0 2px 8px rgba(0, 113, 227, 0.25), 0 1px 2px rgba(0, 0, 0, 0.1) !important;
  transition: all 0.2s var(--ease-apple) !important;
}

.login-btn:hover:not(:disabled) {
  background: var(--apple-blue-hover) !important;
  transform: translateY(-1px);
  box-shadow: 0 4px 16px rgba(0, 113, 227, 0.35), 0 2px 4px rgba(0, 0, 0, 0.1) !important;
}

.login-btn:active:not(:disabled) {
  transform: translateY(0);
  box-shadow: 0 1px 4px rgba(0, 113, 227, 0.2) !important;
}

/* ---- 页脚 ---- */
.login-footer {
  margin-top: 20px;
  font-size: 12px;
  color: #a1a1a6;
  display: flex;
  align-items: center;
  gap: 6px;
}
</style>
