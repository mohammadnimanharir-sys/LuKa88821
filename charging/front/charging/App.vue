<script>
import { isLoggedIn } from './utils/auth'
import { getUnreadCount } from './api/alert'
import { useUserStore } from './store'

export default {
  onLaunch() {
    if (!isLoggedIn()) {
      uni.reLaunch({ url: '/pages/auth/login' })
      return
    }
    this._fetchUnreadCount()
  },
  onShow() {
    if (isLoggedIn()) {
      this._fetchUnreadCount()
    }
  },
  methods: {
    async _fetchUnreadCount() {
      try {
        const res = await getUnreadCount()
        const userStore = useUserStore()
        userStore.updateUnreadCount(res.count || 0)
      } catch (_) {}
    }
  }
}
</script>

<style lang="scss">
@import '@climblee/uv-ui/index.scss';

page {
  background-color: #f5f5f5;
  font-family: -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif;
}

.card {
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  padding: 16px;
  margin-bottom: 12px;
}

.primary-color { color: #1890ff; }
.success-color { color: #52c41a; }
.danger-color  { color: #ff4d4f; }
.warning-color { color: #faad14; }
.gray-color    { color: #999999; }
</style>
