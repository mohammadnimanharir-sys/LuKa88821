<template>
  <div>
    <div class="page-header">
      <h2>设备管理</h2>
      <p>共 {{ deviceStore.devices.length }} 台设备</p>
    </div>

    <!-- 筛选栏 -->
    <el-card shadow="never" style="margin-bottom: 16px">
      <el-row :gutter="12" align="middle">
        <el-col :span="8">
          <el-input
            v-model="searchText"
            placeholder="搜索设备名称/ID/位置"
            clearable
            :prefix-icon="Search"
          />
        </el-col>
        <el-col :span="6">
          <el-select v-model="filterStatus" placeholder="全部状态" clearable style="width: 100%">
            <el-option label="充电中" value="charging" />
            <el-option label="在线空闲" value="online" />
            <el-option label="故障" value="fault" />
            <el-option label="离线" value="offline" />
          </el-select>
        </el-col>
        <el-col :span="10" style="text-align: right">
          <el-button :icon="Refresh" @click="deviceStore.fetchDevices()" :loading="deviceStore.loading">
            刷新
          </el-button>
          <el-button type="primary" :icon="Plus" @click="bindDialogVisible = true">
            绑定设备
          </el-button>
        </el-col>
      </el-row>
    </el-card>

    <!-- 设备表格 -->
    <el-card shadow="never">
      <el-table
        :data="filteredDevices"
        v-loading="deviceStore.loading"
        row-key="id"
        @row-click="(row) => $router.push(`/devices/${row.id}`)"
        style="cursor: pointer"
      >
        <el-table-column label="设备名称" min-width="140">
          <template #default="{ row }">
            <div class="device-name-cell">
              <span class="device-name">{{ row.device_name || '未命名' }}</span>
              <span class="device-id-text">{{ row.device_id }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" effect="light">
              <span class="status-dot" :class="'dot-' + row.status" />
              {{ statusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="位置" prop="location" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.location || '—' }}
          </template>
        </el-table-column>

        <el-table-column label="设备型号" prop="device_type" width="120" />

        <el-table-column label="最后在线" width="160">
          <template #default="{ row }">
            {{ row.last_online ? dayjs(row.last_online).format('YYYY-MM-DD HH:mm') : '—' }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="120" align="center">
          <template #default="{ row }">
            <el-button text type="primary" size="small" @click.stop="$router.push(`/devices/${row.id}`)">
              详情
            </el-button>
            <el-button text type="danger" size="small" @click.stop="handleUnbind(row)">
              解绑
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 绑定设备对话框 -->
    <el-dialog v-model="bindDialogVisible" title="绑定新设备" width="400px">
      <el-form :model="bindForm" label-width="80px">
        <el-form-item label="设备 ID">
          <el-input v-model="bindForm.deviceId" placeholder="请输入设备 device_id" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="bindDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="bindLoading" @click="handleBind">确认绑定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { useDeviceStore } from '@/store/device'
import { deviceApi } from '@/api'
import { connectStatusSocket } from '@/utils/socket'

const deviceStore = useDeviceStore()

const searchText = ref('')
const filterStatus = ref('')
const bindDialogVisible = ref(false)
const bindLoading = ref(false)
const bindForm = ref({ deviceId: '' })

const filteredDevices = computed(() => {
  return deviceStore.devices.filter((d) => {
    const matchSearch =
      !searchText.value ||
      (d.device_name || '').includes(searchText.value) ||
      d.device_id.includes(searchText.value) ||
      (d.location || '').includes(searchText.value)
    const matchStatus = !filterStatus.value || d.status === filterStatus.value
    return matchSearch && matchStatus
  })
})

// 全局状态监听：设备上下线事件到达后实时更新 Pinia store
let disconnectStatusSocket = null
let pollTimer = null

const startStatusPoll = () => {
  stopStatusPoll()
  // 每 15 秒静默刷新设备列表，作为 WebSocket 兜底
  pollTimer = setInterval(() => {
    deviceStore.fetchDevices()
  }, 15000)
}

const stopStatusPoll = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

onMounted(async () => {
  await deviceStore.fetchDevices()
  disconnectStatusSocket = connectStatusSocket((deviceId, status) => {
    deviceStore.updateDeviceStatus(deviceId, status)
  })
  startStatusPoll()
})
onBeforeUnmount(() => {
  if (disconnectStatusSocket) disconnectStatusSocket()
  stopStatusPoll()
})

async function handleBind() {
  if (!bindForm.value.deviceId.trim()) {
    ElMessage.warning('请输入设备 ID')
    return
  }
  bindLoading.value = true
  try {
    const res = await deviceApi.bind(bindForm.value.deviceId.trim())
    if (res.code === 200) {
      ElMessage.success('绑定成功')
      bindDialogVisible.value = false
      bindForm.value.deviceId = ''
      deviceStore.fetchDevices()
    }
  } finally {
    bindLoading.value = false
  }
}

async function handleUnbind(device) {
  await ElMessageBox.confirm(
    `确定解绑设备「${device.device_name || device.device_id}」吗？`,
    '确认解绑',
    { type: 'warning' }
  )
  const res = await deviceApi.unbind(device.id)
  if (res.code === 200) {
    ElMessage.success('解绑成功')
    deviceStore.fetchDevices()
  }
}

function statusTagType(status) {
  const map = { online: 'success', charging: 'primary', fault: 'danger', offline: 'info' }
  return map[status] || 'info'
}
function statusLabel(status) {
  const map = { online: '在线', charging: '充电中', fault: '故障', offline: '离线' }
  return map[status] || status
}
</script>

<style scoped>
.device-name-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.device-name { font-weight: 600; font-size: 14px; }
.device-id-text { font-size: 11px; color: #c0c4cc; }

.status-dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  margin-right: 4px;
}
.dot-online { background: #67c23a; }
.dot-charging { background: #409eff; animation: blink 1.5s infinite; }
.dot-fault { background: #f56c6c; }
.dot-offline { background: #c0c4cc; }

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}
</style>
