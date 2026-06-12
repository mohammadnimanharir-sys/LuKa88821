<template>
  <view class="container">
    <!-- 自定义导航栏 (背景透明) -->
    <uv-navbar 
      title="个人中心" 
      :fixed="true" 
      :placeholder="false"
      bg-color="transparent"
      title-style="font-weight: bold; color: #fff; font-size: 34rpx;"
      left-icon=""
    />

    <!-- 用户信息头部 (苹果风大圆角背景) -->
    <view class="header-bg">
      <view class="user-header">
        <view class="avatar-section">
          <view class="avatar-wrap" @click="changeAvatar">
            <uv-avatar 
              :src="userInfo?.avatar" 
              size="80" 
              shape="circle"
              custom-style="border: 6rpx solid rgba(255,255,255,0.3); box-shadow: 0 12rpx 30rpx rgba(0,0,0,0.15);"
            />
            <view class="avatar-edit-badge">
              <uv-icon name="camera-fill" color="#fff" :size="18" />
            </view>
          </view>
          <view class="user-meta">
            <view class="nickname-row" @click="openEditNickname">
              <text class="nickname">{{ userInfo?.nickname || '车主' }}</text>
              <uv-icon name="edit-pen" color="rgba(255, 255, 255, 0.7)" :size="18" />
            </view>
            <text class="phone">{{ maskPhone(userInfo?.phone) }}</text>
          </view>
        </view>

        <!-- 数据摘要 -->
        <view class="user-stats">
          <view class="stat-item">
              <text class="stat-value">{{ totalEnergyText }}</text>
              <text class="stat-label">累计充电(kWh)</text>
          </view>
          <view class="divider-v"></view>
          <view class="stat-item">
              <text class="stat-value">{{ vehicleCount }}</text>
              <text class="stat-label">我的车辆</text>

          </view>
          <view class="divider-v"></view>
          <view class="stat-item">
            <navigator url="/charging/notify">
              <text class="stat-value">{{ unreadAlertCount }}</text>
              <text class="stat-label">预警通知</text>
            </navigator>
          </view>
        </view>
      </view>
    </view>

    <view class="content-section">
      <!-- 功能卡片组 1 -->
      <view class="menu-group">
        <view class="menu-item" @click="goDevices">
          <view class="menu-left">
            <view class="icon-box bg-blue-light">
              <uv-icon name="grid" color="#007AFF" :size="22" />
            </view>
            <text class="menu-label">我的设备</text>
          </view>
          <uv-icon name="arrow-right" color="#C7C7CC" :size="20" />
        </view>
        <view class="divider-h"></view>
        <view class="menu-item" @click="goHistory">
          <view class="menu-left">
            <view class="icon-box bg-green-light">
              <uv-icon name="file-text" color="#34C759" :size="22" />
            </view>
            <text class="menu-label">充电历史</text>
          </view>
          <uv-icon name="arrow-right" color="#C7C7CC" :size="20" />
        </view>
        <view class="divider-h"></view>
        <view class="menu-item" @click="goNotifySetting">
          <view class="menu-left">
            <view class="icon-box bg-orange-light">
              <uv-icon name="bell" color="#FF9500" :size="22" />
            </view>
            <text class="menu-label">消息通知设置</text>
          </view>
          <uv-icon name="arrow-right" color="#C7C7CC" :size="20" />
        </view>
      </view>

      <!-- 功能卡片组 2 -->
      <view class="menu-group">
        <view class="menu-item" @click="goSetPassword">
          <view class="menu-left">
            <view class="icon-box bg-purple-light">
              <uv-icon name="setting" color="#AF52DE" :size="22" />
            </view>
            <text class="menu-label">账号与安全</text>
          </view>
          <uv-icon name="arrow-right" color="#C7C7CC" :size="20" />
        </view>
        <view class="divider-h"></view>
        <view class="menu-item" @click="goAbout">
          <view class="menu-left">
            <view class="icon-box bg-gray-light">
              <uv-icon name="info-circle" color="#8E8E93" :size="22" />
            </view>
            <text class="menu-label">关于我们</text>
          </view>
          <uv-icon name="arrow-right" color="#C7C7CC" :size="20" />
        </view>
      </view>

      <!-- 退出登录 -->
      <view class="action-section">
        <view class="logout-btn" @click="handleLogout">
          <text v-if="!loggingOut">退出当前账号</text>
          <uv-loading-icon v-else color="#FF3B30" :size="24" />
        </view>
        <view class="delete-account" @click="handleDeleteAccount">
          <text>注销账户</text>
        </view>
      </view>

      <view class="version-info">
        <text>智安充电卫士 v1.0.0</text>
        <text class="copy">Copyright © 2024 Smart Charging</text>
      </view>
    </view>

    <!-- 修改昵称弹窗 (苹果风 Bottom Sheet) -->
    <uv-popup :show="showNicknamePopup" mode="bottom" round="24" @close="showNicknamePopup = false">
      <view class="popup-content">
        <view class="popup-header">
          <text class="popup-title">修改昵称</text>
          <uv-icon name="close" color="#C7C7CC" :size="20" @click="showNicknamePopup = false" />
        </view>
        <view class="popup-body">
          <view class="input-wrap">
            <uv-input
              v-model="nicknameInput"
              placeholder="请输入新昵称"
              :maxlength="20"
              border="none"
              fontSize="30rpx"
              custom-style="padding: 24rpx; background-color: #F2F2F7; border-radius: 16rpx;"
            />
          </view>
          <uv-button 
            text="确认修改" 
            color="linear-gradient(to right, #007AFF, #0056b3)"
            shape="circle" 
            :loading="savingNickname" 
            @click="submitNickname" 
            custom-style="height: 90rpx; margin-top: 40rpx; font-weight: 600;"
          />
        </view>
      </view>
    </uv-popup>

    <!-- 设置密码弹窗 -->
    <uv-popup :show="showPasswordPopup" mode="bottom" round="24" @close="showPasswordPopup = false">
      <view class="popup-content">
        <view class="popup-header">
          <text class="popup-title">修改密码</text>
          <uv-icon name="close" color="#C7C7CC" :size="20" @click="showPasswordPopup = false" />
        </view>
        <view class="popup-body">
          <view class="input-group">
            <uv-input
              v-model="pwdForm.password"
              type="password"
              placeholder="请输入新密码（至少6位）"
              border="none"
              fontSize="30rpx"
              custom-style="padding: 24rpx; background-color: #F2F2F7; border-radius: 16rpx; margin-bottom: 20rpx;"
            />
            <uv-input
              v-model="pwdForm.confirmPassword"
              type="password"
              placeholder="请再次输入密码"
              border="none"
              fontSize="30rpx"
              custom-style="padding: 24rpx; background-color: #F2F2F7; border-radius: 16rpx;"
            />
          </view>
          <uv-button 
            text="确认修改" 
            color="linear-gradient(to right, #007AFF, #0056b3)"
            shape="circle" 
            :loading="savingPassword" 
            @click="submitSetPassword" 
            custom-style="height: 90rpx; margin-top: 40rpx; font-weight: 600;"
          />
        </view>
      </view>
    </uv-popup>
  </view>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { useUserStore } from '@/store'
import { setPassword, updateProfile } from '@/api/auth'
import { getBatteries } from '@/api/battery'
import { getChargingSummary } from '@/api/charging'
import { storage } from '@/utils/storage'

const userStore = useUserStore()
const userInfo = computed(() => userStore.userInfo)
const unreadAlertCount = computed(() => userStore.unreadAlertCount)

const totalEnergyKwh = ref(0)
const vehicleCount = ref(0)
const totalEnergyText = computed(() => Number(totalEnergyKwh.value || 0).toFixed(3))

const loggingOut = ref(false)
const showPasswordPopup = ref(false)
const savingPassword = ref(false)
const showNicknamePopup = ref(false)
const savingNickname = ref(false)
const nicknameInput = ref('')
const pwdForm = reactive({ password: '', confirmPassword: '' })

const loadStats = async () => {
  const [summary, batteries] = await Promise.all([
    getChargingSummary().catch(() => ({ total_energy_kwh: 0 })),
    getBatteries().catch(() => [])
  ])

  totalEnergyKwh.value = summary?.total_energy_kwh ?? 0
  vehicleCount.value = Array.isArray(batteries) ? batteries.length : 0
  await userStore.fetchUnreadAlertCount().catch(() => {})
}

onShow(() => {
  loadStats().catch(() => {})
})

const maskPhone = (phone) => {
  if (!phone) return ''
  return phone.replace(/(\d{3})\d{4}(\d{4})/, '$1****$2')
}

const openEditNickname = () => {
  nicknameInput.value = userInfo.value?.nickname || ''
  showNicknamePopup.value = true
}

const submitNickname = async () => {
  const name = nicknameInput.value.trim()
  if (!name) return uni.showToast({ title: '昵称不能为空', icon: 'none' })
  if (name.length > 20) return uni.showToast({ title: '昵称不能超过20个字符', icon: 'none' })
  savingNickname.value = true
  try {
    await updateProfile({ nickname: name })
    const updated = { ...userStore.userInfo, nickname: name }
    userStore.$patch({ userInfo: updated })
    storage.setUserInfo(updated)
    showNicknamePopup.value = false
    uni.showToast({ title: '昵称已更新', icon: 'success' })
  } catch (err) {
    const msg = err?.message || err?.msg || '修改失败，请重试'
    uni.showToast({ title: msg, icon: 'none', duration: 2500 })
  } finally {
    savingNickname.value = false
  }
}

const changeAvatar = () => {
  uni.chooseImage({
    count: 1,
    sizeType: ['compressed'],
    sourceType: ['album', 'camera'],
    success: async (res) => {
      const path = res.tempFilePaths[0]
      uni.getFileSystemManager().readFile({
        filePath: path,
        encoding: 'base64',
        success: async (r) => {
          const base64 = 'data:image/jpeg;base64,' + r.data
          try {
            await updateProfile({ avatar: base64 })
            const updated = { ...userStore.userInfo, avatar: base64 }
            userStore.$patch({ userInfo: updated })
            storage.setUserInfo(updated)
            uni.showToast({ title: '头像已更新', icon: 'success' })
          } catch (_) {}
        }
      })
    }
  })
}

const goDevices = () => uni.navigateTo({ url: '/pages/device/manage' })
const goHistory = () => uni.navigateTo({ url: '/pages/history/index' })
const goNotifySetting = () => uni.showToast({ title: '功能开发中', icon: 'none' })
const goAbout = () => uni.showToast({ title: '智安充电卫士 v1.0.0', icon: 'none' })

const goSetPassword = () => {
  pwdForm.password = ''
  pwdForm.confirmPassword = ''
  showPasswordPopup.value = true
}

const submitSetPassword = async () => {
  const { password, confirmPassword } = pwdForm
  if (!password || password.length < 6) return uni.showToast({ title: '密码不能少于6位', icon: 'none' })
  if (password !== confirmPassword) return uni.showToast({ title: '两次密码不一致', icon: 'none' })
  savingPassword.value = true
  try {
    await setPassword(password)
    uni.showToast({ title: '密码设置成功', icon: 'success' })
    showPasswordPopup.value = false
  } catch (_) {
  } finally {
    savingPassword.value = false
  }
}

const handleLogout = async () => {
  const { confirm } = await new Promise(resolve =>
    uni.showModal({ 
      title: '确认退出', 
      content: '确定要退出当前账号吗？',
      confirmColor: '#FF3B30',
      success: resolve 
    })
  )
  if (!confirm) return
  loggingOut.value = true
  try { 
    await userStore.logout() 
  } finally { 
    loggingOut.value = false 
  }
}

const handleDeleteAccount = async () => {
  const { confirm } = await new Promise(resolve =>
    uni.showModal({
      title: '注销账户',
      content: '注销后账户数据将永久删除且无法恢复，确定继续吗？',
      confirmColor: '#FF3B30',
      success: resolve
    })
  )
  if (!confirm) return
  try { 
    await userStore.deleteAccount() 
  } catch (_) {}
}
</script>

<style lang="scss" scoped>
.container {
  min-height: 100vh;
  background-color: #F2F2F7;
  display: flex;
  flex-direction: column;
}

.header-bg {
  background: linear-gradient(135deg, #007AFF, #0056b3);
  padding-bottom: 60rpx;
  border-bottom-left-radius: 60rpx;
  border-bottom-right-radius: 60rpx;
  box-shadow: 0 10rpx 30rpx rgba(0,122,255,0.15);
}

.user-header {
  padding: 180rpx 40rpx 0;
  
  .avatar-section {
    display: flex;
    align-items: center;
    gap: 30rpx;
    margin-bottom: 60rpx;
  }
  
  .avatar-wrap {
    position: relative;
    
    .avatar-edit-badge {
      position: absolute;
      bottom: 4rpx;
      right: 4rpx;
      width: 44rpx;
      height: 44rpx;
      background-color: #007AFF;
      border: 4rpx solid #fff;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;

      .camera-icon-text {
        font-size: 24rpx;
        color: #fff;
        font-weight: bold;
      }
    }
  }
  
  .user-meta {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 8rpx;
    
    .nickname-row {
      display: flex;
      align-items: center;
      gap: 12rpx;
      
      .nickname {
        font-size: 40rpx;
        font-weight: 700;
        color: #fff;
      }

      .edit-icon-text {
        font-size: 28rpx;
        color: rgba(255, 255, 255, 0.7);
        font-weight: bold;
      }
    }
  }
    
    .phone {
      font-size: 26rpx;
      color: rgba(255,255,255,0.8);
    }
}

.user-stats {
  display: flex;
  justify-content: space-around;
  align-items: center;
  background-color: rgba(255,255,255,0.1);
  padding: 30rpx 0;
  border-radius: 30rpx;
  backdrop-filter: blur(10px);
  
  .stat-item {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6rpx;
    
    .stat-value {
      font-size: 34rpx;
      font-weight: 700;
      color: #fff;
    }
    
    .stat-label {
      font-size: 24rpx;
      color: rgba(255,255,255,0.7);
    }
  }
  
  .divider-v {
    width: 2rpx;
    height: 40rpx;
    background-color: rgba(255,255,255,0.2);
  }
}

.content-section {
  flex: 1;
  padding: 40rpx;
  display: flex;
  flex-direction: column;
  gap: 30rpx;
}

.menu-group {
  background-color: #fff;
  border-radius: 30rpx;
  overflow: hidden;
  box-shadow: 0 4rpx 20rpx rgba(0,0,0,0.02);
}

.menu-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 30rpx;
  transition: background-color 0.2s;
  
  &:active {
    background-color: #F2F2F7;
  }
  
  .menu-left {
    display: flex;
    align-items: center;
    gap: 20rpx;
    
    .icon-box {
      width: 64rpx;
      height: 64rpx;
      border-radius: 18rpx;
      display: flex;
      align-items: center;
      justify-content: center;
      
      .menu-icon-text {
        font-size: 28rpx;
        font-weight: bold;
      }
    }
    
    .menu-label {
      font-size: 32rpx;
      color: #1C1C1E;
      font-weight: 500;
    }
  }

  .arrow-icon-text {
    font-size: 28rpx;
    color: #C7C7CC;
    font-weight: bold;
    margin-right: 10rpx;
  }
}

.divider-h {
  height: 1rpx;
  background-color: #F2F2F7;
  margin-left: 114rpx;
}

.action-section {
  margin-top: 20rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 30rpx;
  
  .logout-btn {
    width: 100%;
    height: 100rpx;
    background-color: #fff;
    border-radius: 30rpx;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 30rpx;
    font-weight: 600;
    color: #FF3B30;
    box-shadow: 0 4rpx 20rpx rgba(255,59,48,0.05);
    
    &:active {
      background-color: #FFF5F5;
    }
  }

  .delete-account {
    padding: 10rpx 20rpx;
    
    text {
      font-size: 24rpx;
      color: #C7C7CC;
      text-decoration: underline;
    }
  }
}

.version-info {
  margin-top: auto;
  padding-bottom: 40rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
  
  text {
    font-size: 24rpx;
    color: #AEAEB2;
  }
  
  .copy {
    font-size: 20rpx;
    color: #C7C7CC;
  }
}

.popup-content {
  padding-bottom: calc(40rpx + env(safe-area-inset-bottom));
  
  .popup-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 40rpx;
    border-bottom: 1rpx solid #F2F2F7;
    
    .popup-title {
        font-size: 34rpx;
        font-weight: 700;
        color: #1C1C1E;
      }

      .close-icon-text {
        font-size: 44rpx;
        color: #C7C7CC;
        line-height: 1;
        padding: 10rpx;
      }
  }
  
  .popup-body {
    padding: 40rpx;
  }
}

.bg-blue-light { background-color: rgba(0, 122, 255, 0.1); }
.bg-green-light { background-color: rgba(52, 199, 89, 0.1); }
.bg-orange-light { background-color: rgba(255, 149, 0, 0.1); }
.bg-purple-light { background-color: rgba(175, 82, 222, 0.1); }
.bg-gray-light { background-color: rgba(142, 142, 147, 0.1); }
</style>
