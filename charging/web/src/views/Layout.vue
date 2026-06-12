<template>
  <div class="layout">
    <!-- 侧边栏 -->
    <aside :class="['sidebar', { collapsed }]">
      <!-- Logo -->
      <div class="sidebar-logo">
        <div class="logo-icon">
          <svg width="20" height="20" viewBox="0 0 32 32" fill="none">
            <path d="M16 4c-1.1 0-2 .9-2 2v9l-5 5c-.8.8-.8 2 0 2.8.4.4.9.6 1.4.6s1-.2 1.4-.6L16 17.8l4.6 4.6c.4.4.9.6 1.4.6s1-.2 1.4-.6c.8-.8.8-2 0-2.8L18 15V6c0-1.1-.9-2-2-2z" fill="white"/>
          </svg>
        </div>
        <span v-show="!collapsed" class="logo-text">智安充电</span>
      </div>

      <!-- 导航菜单 -->
      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          :class="['nav-item', { active: activeMenu === item.path }]"
        >
          <span class="nav-icon" v-html="item.icon"></span>
          <span v-show="!collapsed" class="nav-label">{{ item.label }}</span>
          <span
            v-if="item.badge && unreadCount > 0 && item.path === '/alerts'"
            :class="['nav-badge', { critical: unreadCount >= 10 }]"
          >
            {{ unreadCount > 99 ? '99+' : unreadCount }}
          </span>
        </router-link>
      </nav>

      <!-- 底部 -->
      <div class="sidebar-footer">
        <router-link to="/profile" :class="['nav-item', { active: activeMenu === '/profile' }]">
          <span class="nav-icon">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="8" r="4"/>
              <path d="M4 20c0-4 3.6-7 8-7s8 3 8 7"/>
            </svg>
          </span>
          <span v-show="!collapsed" class="nav-label">账户设置</span>
        </router-link>

        <div class="nav-item collapse-btn" @click="collapsed = !collapsed">
          <span class="nav-icon">
            <svg v-if="!collapsed" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
              <path d="M15 18l-6-6 6-6"/>
            </svg>
            <svg v-else width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
              <path d="M9 18l6-6-6-6"/>
            </svg>
          </span>
          <span v-show="!collapsed" class="nav-label">收起</span>
        </div>
      </div>
    </aside>

    <!-- 主体 -->
    <div class="main-area">
      <!-- 顶栏 -->
      <header class="header apple-card">
        <div class="header-left">
          <h1 class="page-title">{{ currentTitle }}</h1>
        </div>

        <div class="header-right">
          <!-- 刷新按钮 -->
          <button class="header-icon-btn" title="刷新数据" @click="deviceStore.fetchDevices()">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
              <path d="M23 4v6h-6M1 20v-6h6"/>
              <path d="M3.5 9A9 9 0 0 1 20.5 9"/>
              <path d="M20.5 15A9 9 0 0 1 3.5 15"/>
            </svg>
          </button>

          <!-- 通知图标 -->
          <router-link to="/alerts" class="header-icon-btn notif-btn" title="告警中心">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
              <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/>
              <path d="M13.73 21a2 2 0 0 1-3.46 0"/>
            </svg>
            <span v-if="unreadCount > 0" :class="['notif-dot', { critical: unreadCount >= 10 }]">
              {{ unreadCount > 9 ? '9+' : unreadCount }}
            </span>
          </router-link>

          <!-- 用户 -->
          <el-dropdown @command="handleCommand" trigger="click">
            <button class="user-btn">
              <div class="user-avatar">{{ auth.nickname?.charAt(0) || '管' }}</div>
              <span class="user-name">{{ auth.nickname }}</span>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
                <path d="M6 9l6 6 6-6"/>
              </svg>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" style="margin-right:6px"><circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7"/></svg>
                  账户设置
                </el-dropdown-item>
                <el-dropdown-item command="logout" divided style="color: var(--apple-red)">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" style="margin-right:6px"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <!-- 内容 -->
      <main class="main-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/store/auth'
import { useDeviceStore } from '@/store/device'
import { alertApi } from '@/api'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const deviceStore = useDeviceStore()

const collapsed = ref(false)
const unreadCount = ref(0)

const activeMenu = computed(() => '/' + route.path.split('/')[1])

const pageTitles = {
  '/dashboard': '仪表盘',
  '/devices': '设备管理',
  '/alerts': '告警中心',
  '/charging': '充电记录',
  '/profile': '账户设置',
}
const currentTitle = computed(() => pageTitles[activeMenu.value] || '')

const navItems = [
  {
    path: '/dashboard',
    label: '仪表盘',
    icon: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>`,
    badge: true,
  },
  {
    path: '/devices',
    label: '设备管理',
    icon: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>`,
  },
  {
    path: '/alerts',
    label: '告警中心',
    icon: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>`,
    badge: true,
  },
  {
    path: '/charging',
    label: '充电记录',
    icon: `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>`,
  },
]

let alertTimer = null

async function fetchUnread() {
  try {
    const res = await alertApi.unreadCount()
    if (res.code === 200) unreadCount.value = res.data.count
  } catch {}
}

onMounted(() => {
  deviceStore.fetchDevices()
  fetchUnread()
  alertTimer = setInterval(fetchUnread, 30000)
  
  // 监听告警已读事件，刷新未读数
  window.addEventListener('alerts-read', fetchUnread)
})

onBeforeUnmount(() => {
  clearInterval(alertTimer)
  window.removeEventListener('alerts-read', fetchUnread)
})

async function handleCommand(cmd) {
  if (cmd === 'profile') {
    router.push('/profile')
  } else if (cmd === 'logout') {
    await ElMessageBox.confirm('确定要退出登录吗？', '退出登录', { type: 'warning' })
    await auth.logout()
    router.push('/login')
  }
}
</script>

<style scoped>
/* ---- 整体布局 ---- */
.layout {
  display: flex;
  height: 100vh;
  overflow: hidden;
  background: var(--bg-primary);
}

/* ---- 侧边栏 ---- */
.sidebar {
  width: 220px;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border-right: 1px solid rgba(0, 0, 0, 0.06);
  display: flex;
  flex-direction: column;
  transition: width 0.3s var(--ease-apple);
  overflow: hidden;
  flex-shrink: 0;
  z-index: 10;
}

.sidebar.collapsed {
  width: 64px;
}

/* Logo */
.sidebar-logo {
  height: 56px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 16px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
  flex-shrink: 0;
}

.logo-icon {
  width: 32px;
  height: 32px;
  background: var(--apple-blue);
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(0, 113, 227, 0.3);
}

.logo-text {
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
  white-space: nowrap;
  letter-spacing: 0.02em;
}

/* 导航 */
.sidebar-nav {
  flex: 1;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  overflow-y: auto;
  overflow-x: hidden;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border-radius: var(--radius-md);
  text-decoration: none;
  color: var(--text-secondary);
  font-size: 14px;
  font-weight: 500;
  transition: all var(--transition-fast);
  position: relative;
  white-space: nowrap;
  cursor: pointer;
}

.nav-item:hover {
  background: rgba(0, 113, 227, 0.06);
  color: var(--apple-blue);
}

.nav-item.active {
  background: rgba(0, 113, 227, 0.1);
  color: var(--apple-blue);
  font-weight: 600;
}

.nav-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 20px;
}

.nav-label {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
}

.nav-badge {
  min-width: 18px;
  height: 18px;
  background: var(--apple-red);
  color: white;
  border-radius: 9px;
  font-size: 11px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 5px;
  animation: badge-pop 0.3s var(--ease-spring);
}

.nav-badge.critical {
  background: #b20a05;
}

@keyframes badge-pop {
  from { transform: scale(0); }
  to   { transform: scale(1); }
}

/* 底部 */
.sidebar-footer {
  padding: 8px;
  border-top: 1px solid rgba(0, 0, 0, 0.05);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.collapse-btn {
  color: var(--text-tertiary);
}

/* ---- 主体 ---- */
.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-width: 0;
}

/* ---- 顶栏 ---- */
.header {
  height: 56px;
  background: rgba(255, 255, 255, 0.88) !important;
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border-bottom: 1px solid rgba(0, 0, 0, 0.05) !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  flex-shrink: 0;
}

.page-title {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: -0.2px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 6px;
}

.header-icon-btn {
  width: 34px;
  height: 34px;
  border: none;
  background: transparent;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--text-secondary);
  transition: all var(--transition-fast);
  text-decoration: none;
  position: relative;
}

.header-icon-btn:hover {
  background: rgba(0, 0, 0, 0.05);
  color: var(--text-primary);
}

.notif-btn {
  position: relative;
}

.notif-dot {
  position: absolute;
  top: 4px;
  right: 4px;
  min-width: 16px;
  height: 16px;
  background: var(--apple-red);
  color: white;
  border-radius: 8px;
  font-size: 10px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 4px;
  border: 1.5px solid white;
}

.notif-dot.critical {
  background: #b20a05;
}

/* 用户按钮 */
.user-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px 4px 4px;
  border: none;
  background: transparent;
  border-radius: var(--radius-full);
  cursor: pointer;
  transition: all var(--transition-fast);
  color: var(--text-secondary);
}

.user-btn:hover {
  background: rgba(0, 0, 0, 0.05);
}

.user-avatar {
  width: 28px;
  height: 28px;
  background: var(--apple-blue);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
}

.user-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

/* ---- 内容区 ---- */
.main-content {
  flex: 1;
  padding: 24px;
  overflow-y: auto;
  background: var(--bg-primary);
}
</style>
