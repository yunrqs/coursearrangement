<template>
  <div class="page-container">
    <el-card>
      <el-tabs v-model="activeTab">
        <el-tab-pane label="执行记录" name="runs">
          <el-table v-loading="runLoading" :data="runs" border stripe>
            <el-table-column prop="batch" label="批次" width="200" />
            <el-table-column prop="planName" label="方案" />
            <el-table-column prop="total" label="任务数" width="90" />
            <el-table-column prop="success" label="成功" width="80" />
            <el-table-column prop="conflict" label="冲突" width="80" />
            <el-table-column prop="cost" label="代价" width="80" />
            <el-table-column prop="duration" label="耗时(秒)" width="100" />
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="createdAt" label="执行时间" width="180" />
          </el-table>
          <div class="pagination-wrap">
            <el-pagination v-model:current-page="runQuery.page" v-model:page-size="runQuery.size" :total="runTotal" layout="total, prev, pager, next" @current-change="loadRuns" />
          </div>
        </el-tab-pane>

        <el-tab-pane label="调课日志" name="logs">
          <el-table v-loading="logLoading" :data="logs" border stripe>
            <el-table-column prop="operator" label="操作人" width="120" />
            <el-table-column prop="before" label="调整前" />
            <el-table-column prop="after" label="调整后" />
            <el-table-column prop="reason" label="原因" width="160" />
            <el-table-column prop="createdAt" label="时间" width="180" />
          </el-table>
          <div class="pagination-wrap">
            <el-pagination v-model:current-page="logQuery.page" v-model:page-size="logQuery.size" :total="logTotal" layout="total, prev, pager, next" @current-change="loadLogs" />
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { scheduleApi } from '@/api/schedule'

const activeTab = ref('runs')
const runs = ref([])
const logs = ref([])
const runLoading = ref(false)
const logLoading = ref(false)
const runTotal = ref(0)
const logTotal = ref(0)
const runQuery = reactive({ page: 1, size: 10 })
const logQuery = reactive({ page: 1, size: 10 })

async function loadRuns() {
  runLoading.value = true
  try {
    const d = await scheduleApi.runs(runQuery)
    runs.value = d.list || []
    runTotal.value = d.total || 0
  } finally {
    runLoading.value = false
  }
}

async function loadLogs() {
  logLoading.value = true
  try {
    const d = await scheduleApi.adjustLogs(logQuery)
    logs.value = d.list || []
    logTotal.value = d.total || 0
  } finally {
    logLoading.value = false
  }
}

onMounted(() => {
  loadRuns()
  loadLogs()
})
</script>
