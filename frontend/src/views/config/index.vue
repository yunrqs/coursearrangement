<template>
  <div class="page-container">
    <el-card v-loading="loading">
      <template #header>排课规则配置</template>
      <el-form :model="form.rules" label-width="160px" style="max-width: 560px">
        <el-form-item label="周末排课">
          <el-switch v-model="form.rules.weekendEnabled" />
        </el-form-item>
        <el-form-item label="连堂节数上限">
          <el-input-number v-model="form.rules.maxContinuous" :min="1" :max="8" />
        </el-form-item>
        <el-form-item label="默认日课时上限">
          <el-input-number v-model="form.rules.defaultDailyLimit" :min="1" :max="12" />
        </el-form-item>
        <el-form-item label="默认周课时上限">
          <el-input-number v-model="form.rules.defaultWeeklyLimit" :min="1" :max="40" />
        </el-form-item>
      </el-form>
    </el-card>

    <el-card style="margin-top: 16px" v-loading="loading">
      <template #header>功能开关</template>
      <el-form :model="form.switches" label-width="160px" style="max-width: 560px">
        <el-form-item label="启用连堂约束">
          <el-switch v-model="form.switches.continuousEnabled" />
        </el-form-item>
        <el-form-item label="启用禁排约束">
          <el-switch v-model="form.switches.forbiddenEnabled" />
        </el-form-item>
        <el-form-item label="启用优先级">
          <el-switch v-model="form.switches.priorityEnabled" />
        </el-form-item>
      </el-form>
    </el-card>

    <div style="margin-top: 16px">
      <el-button type="primary" :loading="saving" @click="save">保存配置</el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { configApi } from '@/api/config'

const loading = ref(false)
const saving = ref(false)
const form = reactive({
  rules: { weekendEnabled: false, maxContinuous: 2, defaultDailyLimit: 4, defaultWeeklyLimit: 20 },
  switches: { continuousEnabled: true, forbiddenEnabled: true, priorityEnabled: true }
})

async function load() {
  loading.value = true
  try {
    const data = await configApi.get()
    if (data) Object.assign(form, data)
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  try {
    await configApi.save({ ...form })
    ElMessage.success('保存成功')
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>
