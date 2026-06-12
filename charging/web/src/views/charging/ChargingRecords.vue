<template>
  <div>
    <div class="page-header">
      <h2>充电记录</h2>
      <p>查询历史充电数据，支持按设备和时间筛选</p>
    </div>

    <!-- 筛选栏 -->
    <el-card shadow="never" style="margin-bottom: 16px">
      <el-row :gutter="12" align="middle">
        <el-col :span="7">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-col>
        <el-col :span="5">
          <el-select v-model="filterDevice" placeholder="全部设备" clearable style="width: 100%">
            <el-option
              v-for="d in deviceStore.devices"
              :key="d.device_id"
              :label="d.device_name || d.device_id"
              :value="d.device_id"
            />
          </el-select>
        </el-col>
        <el-col :span="12" style="text-align: right">
          <el-button :icon="Search" type="primary" @click="handleSearch">查询</el-button>
          <el-button :icon="Refresh" @click="resetFilter">重置</el-button>
          <el-button :icon="Download" @click="handleExport" :loading="exporting">
            导出 CSV
          </el-button>
        </el-col>
      </el-row>
    </el-card>

    <!-- 汇总数据 -->
    <el-card shadow="never" style="margin-bottom: 16px">
      <el-row :gutter="0">
        <el-col :span="8" class="summary-item">
          <div class="summary-value">{{ summary.total_energy_kwh }} kWh</div>
          <div class="summary-label">总充电量</div>
        </el-col>
        <el-col :span="8" class="summary-item">
          <div class="summary-value">{{ total }}</div>
          <div class="summary-label">充电次数</div>
        </el-col>
        <el-col :span="8" class="summary-item">
          <div class="summary-value">{{ avgDuration }}</div>
          <div class="summary-label">平均时长</div>
        </el-col>
      </el-row>
    </el-card>

    <!-- 记录表格 -->
    <el-card shadow="never">
      <el-table :data="records" v-loading="loading" row-key="id">
        <el-table-column label="设备" width="160" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.device_name || row.device_id || '—' }}
          </template>
        </el-table-column>

        <el-table-column label="开始时间" width="160">
          <template #default="{ row }">
            {{ row.start_time ? dayjs(Number(row.start_time) * 1000).format('YYYY-MM-DD HH:mm') : '—' }}
          </template>
        </el-table-column>

        <el-table-column label="结束时间" width="160">
          <template #default="{ row }">
            {{ row.end_time ? dayjs(Number(row.end_time) * 1000).format('YYYY-MM-DD HH:mm') : '进行中' }}
          </template>
        </el-table-column>

        <el-table-column label="时长" width="100">
          <template #default="{ row }">
            {{ formatDuration(row.duration) }}
          </template>
        </el-table-column>

        <el-table-column label="充电量 (kWh)" width="120" prop="energy_kwh">
          <template #default="{ row }">
            {{ row.energy_kwh != null ? Number(row.energy_kwh).toFixed(3) : '—' }}
          </template>
        </el-table-column>

        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="recordStatusType(row.status)" size="small">
              {{ recordStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          @change="loadRecords"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Refresh, Download } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { chargingApi } from '@/api'
import { useDeviceStore } from '@/store/device'

const deviceStore = useDeviceStore()

const records = ref([])
const loading = ref(false)
const exporting = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const dateRange = ref([])
const filterDevice = ref('')
const summary = ref({ total_energy_kwh: 0 })

const avgDuration = computed(() => {
  const durations = records.value.filter((r) => r.duration > 0).map((r) => r.duration)
  if (!durations.length) return '—'
  const avg = durations.reduce((a, b) => a + b, 0) / durations.length
  return formatDuration(Math.round(avg))
})

function buildParams() {
  const params = { page: page.value, page_size: pageSize.value }
  if (filterDevice.value) params.device_id = filterDevice.value
  if (dateRange.value?.length === 2) {
    params.start_date = dateRange.value[0]
    params.end_date = dateRange.value[1]
  }
  return params
}

async function loadRecords() {
  loading.value = true
  try {
    const res = await chargingApi.records(buildParams())
    if (res.code === 200) {
      if (res.data?.items) {
        records.value = res.data.items
        total.value = res.data.total
      } else {
        records.value = res.data || []
        total.value = records.value.length
      }
    }
  } finally {
    loading.value = false
  }
}

async function loadSummary() {
  try {
    const res = await chargingApi.summary()
    if (res.code === 200) summary.value = res.data
  } catch {}
}

function handleSearch() {
  page.value = 1
  loadRecords()
}

function resetFilter() {
  dateRange.value = []
  filterDevice.value = ''
  page.value = 1
  loadRecords()
}

async function handleExport() {
  exporting.value = true
  try {
    const params = { ...buildParams() }
    delete params.page
    delete params.page_size
    const blob = await chargingApi.exportCsv(params)
    const url = URL.createObjectURL(new Blob([blob]))
    const a = document.createElement('a')
    a.href = url
    a.download = `充电记录_${dayjs().format('YYYYMMDD_HHmm')}.csv`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch {
    ElMessage.error('导出失败，请稍后重试')
  } finally {
    exporting.value = false
  }
}

function formatDuration(seconds) {
  if (!seconds) return '—'
  const h = Math.floor(seconds / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  if (h > 0) return `${h}h ${m}m`
  return `${m} 分钟`
}

function recordStatusType(status) {
  const map = { ongoing: 'primary', completed: 'success', interrupted: 'warning' }
  return map[status] || 'info'
}
function recordStatusLabel(status) {
  const map = { ongoing: '进行中', completed: '已完成', interrupted: '已中断' }
  return map[status] || status
}

onMounted(() => {
  deviceStore.fetchDevices()
  loadRecords()
  loadSummary()
})
</script>

<style scoped>
.summary-item {
  text-align: center;
  padding: 12px 0;
  border-right: 1px solid #ebeef5;
}
.summary-item:last-child { border-right: none; }
.summary-value { font-size: 24px; font-weight: 700; color: #1a1a2e; }
.summary-label { font-size: 12px; color: #909399; margin-top: 4px; }
.pagination { margin-top: 16px; display: flex; justify-content: flex-end; }
</style>
