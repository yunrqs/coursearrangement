<template>
  <div class="page-container">
    <el-card>
      <el-tabs v-model="activeTab">
        <el-tab-pane label="执行记录" name="runs">
          <el-table v-loading="runLoading" :data="runPage" border stripe>
            <el-table-column prop="batch" label="批次" width="230" />
            <el-table-column prop="scheduleId" label="方案 ID" width="100" />
            <el-table-column label="任务/成功/冲突" width="150">
              <template #default="{ row }">{{ summaryOf(row).total_tasks ?? 0 }} / {{ summaryOf(row).scheduled ?? 0 }} / {{ summaryOf(row).conflicts ?? 0 }}</template>
            </el-table-column>
            <el-table-column prop="durationMs" label="耗时(ms)" width="110" />
            <el-table-column prop="createdAt" label="执行时间" width="190" />
            <el-table-column label="操作" width="110">
              <template #default="{ row }">
                <el-button link type="primary" :disabled="!summaryOf(row).tasks?.length" @click="showDetail(row)">查看明细</el-button>
              </template>
            </el-table-column>
          </el-table>
          <div class="pagination-wrap">
            <el-pagination v-model:current-page="runQuery.page" v-model:page-size="runQuery.size" :total="runs.length" layout="total, prev, pager, next" @current-change="() => {}" />
          </div>
        </el-tab-pane>

        <el-tab-pane label="调课日志" name="logs">
          <el-table v-loading="logLoading" :data="logPage" border stripe>
            <el-table-column prop="operatorName" label="操作人" width="120" />
            <el-table-column prop="scheduleId" label="方案 ID" width="100" />
            <el-table-column label="调整前（时间段/教室）" width="200">
              <template #default="{ row }">#{{ row.beforeTimeslotId ?? '-' }} / #{{ row.beforeClassroomId ?? '-' }}</template>
            </el-table-column>
            <el-table-column label="调整后（时间段/教室）" width="200">
              <template #default="{ row }">#{{ row.afterTimeslotId ?? '-' }} / #{{ row.afterClassroomId ?? '-' }}</template>
            </el-table-column>
            <el-table-column prop="createdAt" label="时间" width="190" />
          </el-table>
          <div class="pagination-wrap">
            <el-pagination v-model:current-page="logQuery.page" v-model:page-size="logQuery.size" :total="logs.length" layout="total, prev, pager, next" />
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog v-model="detailVisible" title="排课任务明细" width="760px">
      <el-radio-group v-model="detailFilter" size="small" style="margin-bottom: 8px">
        <el-radio-button value="ALL">全部 {{ detailTasks.length }}</el-radio-button>
        <el-radio-button value="SCHEDULED">成功 {{ detailTasks.filter((t) => t.status === 'SCHEDULED').length }}</el-radio-button>
        <el-radio-button value="FAILED">冲突/未排 {{ detailTasks.filter((t) => t.status !== 'SCHEDULED').length }}</el-radio-button>
      </el-radio-group>
      <el-table :data="detailPage" border stripe size="small" max-height="420">
        <el-table-column prop="course_name" label="课程" min-width="150" />
        <el-table-column prop="teacher_name" label="教师" width="100" />
        <el-table-column prop="class_name" label="班级" min-width="160" />
        <el-table-column prop="weekly_hours" label="周节数" width="80" />
        <el-table-column label="状态" width="150">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button v-if="row.status === 'CONFLICT'" link type="danger" @click="viewConflicts(row)">查看冲突</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog v-model="conflictVisible" :title="`冲突明细：${conflictCourse}`" width="680px">
      <el-empty v-if="!conflictRows.length" description="该课程无冲突" />
      <el-table v-else :data="conflictRows" border stripe size="small" max-height="420">
        <el-table-column prop="courseName" label="冲突课程" min-width="150" />
        <el-table-column prop="courseCode" label="编号" width="110" />
        <el-table-column prop="teacherName" label="教师" width="100" />
        <el-table-column prop="classroomName" label="教室" min-width="140" />
        <el-table-column prop="timeLabel" label="时段" width="130" />
        <el-table-column label="冲突类型" width="130">
          <template #default="{ row }">
            <el-tag v-for="t in row.types" :key="t" size="small" type="danger" style="margin-right: 4px">{{ t }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { scheduleApi } from '@/api/schedule'
import { toList } from '@/api/helper'
import { statusText, statusTag } from '@/utils/taskStatus'

const activeTab = ref('runs')
const detailVisible = ref(false)
const detailFilter = ref('ALL')
const detailTasks = ref([])
const detailPageNo = ref(1)
const detailScheduleId = ref(null)
const conflictVisible = ref(false)
const conflictCourse = ref('')
const conflictRows = ref([])
const runs = ref([])
const logs = ref([])
const runLoading = ref(false)
const logLoading = ref(false)
const runQuery = reactive({ page: 1, size: 10 })
const logQuery = reactive({ page: 1, size: 10 })

const runPage = computed(() => runs.value.slice((runQuery.page - 1) * runQuery.size, runQuery.page * runQuery.size))
const logPage = computed(() => logs.value.slice((logQuery.page - 1) * logQuery.size, logQuery.page * logQuery.size))

const detailPage = computed(() => {
  const list = detailFilter.value === 'ALL'
    ? detailTasks.value
    : detailFilter.value === 'SCHEDULED'
      ? detailTasks.value.filter((t) => t.status === 'SCHEDULED')
      : detailTasks.value.filter((t) => t.status !== 'SCHEDULED')
  return list
})

function showDetail(row) {
  detailTasks.value = summaryOf(row).tasks || []
  detailScheduleId.value = row.scheduleId ?? null
  detailFilter.value = 'ALL'
  detailVisible.value = true
}

async function viewConflicts(task) {
  if (!detailScheduleId.value) return
  const pairs = await scheduleApi.conflicts(detailScheduleId.value)
  conflictRows.value = (pairs || [])
    .filter((p) => p.a.courseId === task.course_id || p.b.courseId === task.course_id)
    .map((p) => {
      const other = p.a.courseId === task.course_id ? p.b : p.a
      return {
        courseName: other.courseName,
        courseCode: other.courseCode,
        teacherName: other.teacherName,
        classroomName: other.classroomName,
        timeLabel: other.timeLabel,
        types: p.types
      }
    })
  conflictCourse.value = task.course_name
  conflictVisible.value = true
}

function summaryOf(row) {
  try {
    return JSON.parse(row.summary || '{}')
  } catch (e) {
    return {}
  }
}

async function loadRuns() {
  runLoading.value = true
  try {
    runs.value = toList(await scheduleApi.runs())
  } finally {
    runLoading.value = false
  }
}

async function loadLogs() {
  logLoading.value = true
  try {
    logs.value = toList(await scheduleApi.adjustLogs())
  } finally {
    logLoading.value = false
  }
}

onMounted(() => {
  loadRuns()
  loadLogs()
})
</script>
