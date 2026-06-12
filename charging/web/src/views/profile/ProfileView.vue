<template>
  <div style="max-width: 600px">
    <div class="page-header">
      <h2>账户设置</h2>
      <p>管理您的物业管理账号信息</p>
    </div>

    <el-card shadow="never">
      <template #header><span class="card-title">基本信息</span></template>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="80px"
        style="max-width: 400px"
      >
        <el-form-item label="昵称" prop="nickname">
          <el-input v-model="form.nickname" placeholder="请输入昵称" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input :value="auth.user?.phone" disabled />
        </el-form-item>
        <el-form-item label="角色">
          <el-tag type="primary">物业管理员</el-tag>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { authApi } from '@/api'
import { useAuthStore } from '@/store/auth'

const auth = useAuthStore()
const formRef = ref(null)
const saving = ref(false)
const form = ref({ nickname: auth.user?.nickname || '' })

const rules = {
  nickname: [{ max: 20, message: '昵称不能超过 20 个字', trigger: 'blur' }],
}

async function handleSave() {
  await formRef.value.validate()
  saving.value = true
  try {
    const res = await authApi.updateProfile({ nickname: form.value.nickname })
    if (res.code === 200) {
      auth.updateUser(res.data)
      ElMessage.success('保存成功')
    }
  } finally {
    saving.value = false
  }
}
</script>
