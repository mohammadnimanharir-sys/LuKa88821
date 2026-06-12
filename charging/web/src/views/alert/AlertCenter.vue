<template>
  <div>
    <div class="page-header">
      <h2>告警中心</h2>
      <p>实时监测所有设备的异常事件</p>
    </div>

    <!-- 筛选栏 -->
    <el-card shadow="never" style="margin-bottom: 16px">
      <el-row :gutter="12" align="middle">
        <el-col :span="5">
          <el-select v-model="filterType" placeholder="全部级别" clearable style="width: 100%">
            <el-option label="紧急级" value="emergency" />
            <el-option label="防护级" value="protect" />
            <el-option label="观察级" value="observe" />
            <el-option label="正常" value="healthy" />
          </el-select>
        </el-col>
        <el-col :span="5">
          <el-select v-model="filterRead" placeholder="全部状态" clearable style="width: 100%">
            <el-option label="未读" value="false" />
            <el-option label="已读" value="true" />
          </el-select>
        </el-col>
        <el-col :span="14" style="text-align: right">
          <el-button :icon="Refresh" @click="loadAlerts()">刷新</el-button>
          <el-button type="primary" @click="markAllRead">全部标为已读</el-button>
        </el-col>
      </el-row>
    </el-card>

    <!-- 告警列表 -->
    <el-card shadow="never">
      <el-table :data="alerts" v-loading="loading" row-key="id">
        <el-table-column label="级别" width="90">
          <template #default="{ row }">
            <el-tag :type="alertTagType(row.type)" effect="dark" size="small">
              {{ alertLabel(row.type) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="告警信息" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="alert-msg" :class="{ unread: !row.is_read }">
              {{ row.message }}
            </div>
          </template>
        </el-table-column>

        <el-table-column label="设备" width="140" show-overflow-tooltip>
          <template #default="{ row }">
            <el-button
              v-if="row.device_id"
              text
              type="primary"
              size="small"
              @click="$router.push(`/devices/${row.device_id}`)"
            >
              {{ row.device_name || row.device_id }}
            </el-button>
            <span v-else>—</span>
          </template>
        </el-table-column>

        <el-table-column label="时间" width="160">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>

        <el-table-column label="状态" width="70" align="center">
          <template #default="{ row }">
            <el-icon v-if="!row.is_read" color="#f56c6c" title="未读"><CircleFilled /></el-icon>
            <el-icon v-else color="#c0c4cc" title="已读"><CircleCheck /></el-icon>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="80" align="center">
          <template #default="{ row }">
            <el-button
              v-if="!row.is_read"
              text
              size="small"
              @click="handleMarkRead(row)"
            >
              标为已读
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @change="loadAlerts"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { alertApi } from '@/api'

const alerts = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const filterType = ref('')
const filterRead = ref('')

async function loadAlerts() {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
    }
    if (filterType.value) params.type = filterType.value
    if (filterRead.value !== '') params.is_read = filterRead.value

    const res = await alertApi.list(params)
    if (res.code === 200) {
      // 兼容分页和非分页返回格式
      if (res.data?.items) {
        alerts.value = res.data.items
        total.value = res.data.total
      } else {
        alerts.value = res.data || []
        total.value = alerts.value.length
      }
    }
  } finally {
    loading.value = false
  }
}

async function handleMarkRead(alert) {
  const res = await alertApi.markRead(alert.id)
  if (res.code === 200) {
    alert.is_read = true
    ElMessage.success('已标记为已读')
  }
}

async function markAllRead() {
  const res = await alertApi.markAllRead()
  if (res.code === 200) {
    ElMessage.success('已全部标记为已读')
    loadAlerts()
    // 通知布局组件刷新未读数
    window.dispatchEvent(new CustomEvent('alerts-read'))
  }
}

watch([filterType, filterRead], () => {
  page.value = 1
  loadAlerts()
})

onMounted(loadAlerts)

function alertTagType(type) {
  const map = { emergency: 'danger', protect: 'warning', observe: 'primary', healthy: 'success' }
  return map[type] || 'info'
}
function alertLabel(type) {
  const map = { emergency: '紧急', protect: '防护', observe: '观察', healthy: '正常' }
  return map[type] || type
}

function formatTime(ts) {
  if (!ts) return '—'
  // 兼容秒级时间戳、毫秒级时间戳和 ISO 字符串
  if (typeof ts === 'number') {
    return dayjs(ts > 1e12 ? ts : ts * 1000).format('YYYY-MM-DD HH:mm:ss')
  }
  return dayjs(ts).format('YYYY-MM-DD HH:mm:ss')
}
</script>

<style scoped>
.alert-msg { color: #333; }
.alert-msg.unread { font-weight: 600; color: #1a1a2e; }
.pagination { margin-top: 16px; display: flex; justify-content: flex-end; }
</style>
