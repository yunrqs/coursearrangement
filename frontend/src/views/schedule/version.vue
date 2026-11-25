<template>
  <div class="page-container">
    <el-card>
      <div class="table-toolbar">
        <el-button type="primary" :icon="Plus" @click="$router.push('/schedule/generate')">新建排课方案</el-button>
      </div>
      <el-table v-loading="loading" :data="plans" border stripe>
        <el-table-column prop="name" label="方案名称" />
        <el-table-column prop="version" label="版本" width="100" />
        <el-table-column prop="semester" label="学期" width="140" />
        <el-table-column prop="createdAt" label="创建时间" width="180" />
        <el-table-column label="默认方案" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.isDefault" type="success" size="small">当前生效</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="$router.push('/schedule/timetable')">查看课表</el-button>
            <el-button v-if="!row.isDefault" link type="success" @click="setDefault(row)">设为默认</el-button>
            <el-button link type="danger" @click="onRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { scheduleApi } from '@/api/schedule'

const loading = ref(false)
const plans = ref([])

async function load() {
  loading.value = true
  try {
    plans.value = await scheduleApi.plans()
  } finally {
    loading.value = false
  }
}

async function setDefault(row) {
  await scheduleApi.setDefault(row.id)
  ElMessage.success('已设为默认方案')
  load()
}

async function onRemove(row) {
  await ElMessageBox.confirm(`确认删除方案「${row.name}」？`, '提示', { type: 'warning' })
  await scheduleApi.removePlan(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(load)
</script>
