<template>
  <div class="page-container">
    <el-card>
      <div class="table-toolbar">
        <span class="tip">点击单元格切换「教学 / 休息」，保存后生效于排课算法（仅教学时段可排课）。</span>
        <div style="margin-left: auto">
          <el-button :icon="RefreshLeft" @click="load">重置</el-button>
          <el-button type="primary" :icon="Check" @click="save">保存</el-button>
        </div>
      </div>

      <el-table :data="grid" border>
        <el-table-column prop="label" label="星期" width="120" class-name="period-header" />
        <el-table-column v-for="p in periods" :key="p" :label="`第${p}节`" align="center">
          <template #default="{ row }">
            <el-tag
              :type="row.slots[p].isTeaching ? 'success' : 'info'"
              class="slot-cell"
              effect="dark"
              @click="toggle(row.slots[p])"
            >
              {{ row.slots[p].isTeaching ? '教学' : '休息' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Check, RefreshLeft } from '@element-plus/icons-vue'
import { timeslotApi } from '@/api/timeslot'

const WEEK = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const periods = [1, 2, 3, 4, 5, 6, 7, 8]
const grid = ref([])
const all = ref([])

function buildGrid(list) {
  const rows = []
  for (let w = 1; w <= 5; w++) {
    const slots = {}
    periods.forEach((p) => (slots[p] = { weekday: w, startPeriod: p, endPeriod: p, isTeaching: true }))
    rows.push({ label: WEEK[w - 1], slots })
  }
  list.forEach((ts) => {
    if (ts.weekday >= 1 && ts.weekday <= 5 && rows[ts.weekday - 1] && rows[ts.weekday - 1].slots[ts.startPeriod]) {
      rows[ts.weekday - 1].slots[ts.startPeriod] = { ...ts }
    }
  })
  return rows
}

function toggle(slot) {
  slot.isTeaching = !slot.isTeaching
}

async function load() {
  all.value = await timeslotApi.list()
  grid.value = buildGrid(all.value)
}

async function save() {
  const flat = []
  grid.value.forEach((row) => {
    periods.forEach((p) => flat.push(row.slots[p]))
  })
  await timeslotApi.batchSave(flat)
  ElMessage.success('保存成功')
  load()
}

onMounted(load)
</script>

<style scoped>
.tip {
  color: #909399;
  font-size: 13px;
}

.slot-cell {
  cursor: pointer;
  user-select: none;
  min-width: 52px;
}
</style>
