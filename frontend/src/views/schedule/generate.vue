<template>
  <div class="page-container">
    <el-row :gutter="16">
      <el-col :span="8">
        <el-card>
          <template #header>发起自动排课</template>
          <el-form label-width="90px">
            <el-form-item label="方案名称">
              <el-input v-model="form.name" placeholder="如 2025-2026-1 秋季课表" />
            </el-form-item>
            <el-form-item label="学期">
              <el-select v-model="form.term" placeholder="选择要排课的学期" style="width: 100%">
                <el-option v-for="t in termOptions" :key="t.value" :label="t.label" :value="t.value" />
              </el-select>
              <div class="term-tip">默认「全部学期」，会排所有配课；选择具体学期则只排该学期的配课。配课学期在「课程计划」里维护。</div>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="running" @click="generate">一键排课</el-button>
            </el-form-item>
          </el-form>
          <el-divider content-position="left">算法说明</el-divider>
          <p class="desc">系统读取课程计划、教室、时间片、班级人数与各类约束，运行模拟退火算法生成无冲突课表，并输出结果摘要与执行记录。</p>
        </el-card>
      </el-col>

      <el-col :span="16">
        <el-card>
          <template #header>排课结果摘要</template>
          <el-empty v-if="!summary" description="尚未执行排课" />
          <template v-else>
            <el-row :gutter="16">
              <el-col :span="6"><stat label="任务总数" :value="result.total" color="#409eff" /></el-col>
              <el-col :span="6"><stat label="排课成功" :value="result.scheduled" color="#67c23a" /></el-col>
              <el-col :span="6"><stat label="冲突数" :value="result.conflicts" color="#f56c6c" /></el-col>
              <el-col :span="6"><stat label="未排数" :value="result.unscheduled" color="#e6a23c" /></el-col>
            </el-row>
            <el-row :gutter="16" style="margin-top: 16px">
              <el-col :span="6"><stat label="成功率" :value="`${(result.successRate * 100).toFixed(1)}%`" color="#67c23a" /></el-col>
              <el-col :span="6"><stat label="算法代价" :value="result.cost" color="#909399" /></el-col>
              <el-col :span="6"><stat label="耗时(秒)" :value="result.duration" color="#909399" /></el-col>
            </el-row>

            <el-divider content-position="left">排课明细</el-divider>
            <el-radio-group v-model="taskFilter" size="small" style="margin-bottom: 8px">
              <el-radio-button value="ALL">全部 {{ result.tasks.length }}</el-radio-button>
              <el-radio-button value="SCHEDULED">成功 {{ result.tasks.filter((t) => t.status === 'SCHEDULED').length }}</el-radio-button>
              <el-radio-button value="FAILED">冲突/未排 {{ result.tasks.filter((t) => t.status !== 'SCHEDULED').length }}</el-radio-button>
            </el-radio-group>
            <el-table :data="filteredTasks" border stripe size="small" max-height="360">
              <el-table-column prop="courseName" label="课程" min-width="150" />
              <el-table-column prop="teacherName" label="教师" width="100" />
              <el-table-column prop="className" label="班级" min-width="160" />
              <el-table-column prop="term" label="学期" width="120" />
              <el-table-column prop="weeklyHours" label="周节数" width="80" />
              <el-table-column label="状态" width="150">
                <template #default="{ row }">
                  <el-tag :type="statusTag(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="100" fixed="right">
                <template #default="{ row }">
                  <el-button v-if="row.status === 'CONFLICT'" link type="danger" @click="viewConflicts(row)">查看冲突</el-button>
                </template>
              </el-table-column>
            </el-table>

            <div style="margin-top: 16px">
              <el-button type="primary" @click="$router.push('/schedule/timetable')">查看课表</el-button>
              <el-button @click="$router.push('/schedule/runs')">查看执行记录</el-button>
            </div>
          </template>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="conflictDialog" :title="`冲突明细：${conflictCourse}`" width="680px">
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
import { ElMessage } from 'element-plus'
import { defineComponent, h } from 'vue'
import { scheduleApi } from '@/api/schedule'
import { coursePlanApi } from '@/api/course-plan'
import { toList } from '@/api/helper'
import { statusText, statusTag } from '@/utils/taskStatus'

const running = ref(false)
const summary = ref(null)
const taskFilter = ref('ALL')
const termOptions = ref([])
const form = reactive({ name: '2025-2026-1 秋季课表', term: '' })
const scheduleId = ref(null)
const conflictDialog = ref(false)
const conflictCourse = ref('')
const conflictRows = ref([])

async function loadTerms() {
  const courses = toList(await coursePlanApi.list())
  const counter = new Map()
  courses.forEach((c) => {
    const key = c.term || '未设置学期'
    counter.set(key, (counter.get(key) || 0) + 1)
  })
  const options = [...counter.entries()]
    .sort((a, b) => b[1] - a[1])
    .map(([term, count]) => ({
      value: term === '未设置学期' ? '未设置学期' : term,
      label: `${term}（${count} 门配课）`
    }))
  // 默认排全部学期，避免新建配课因学期不同而被过滤掉
  termOptions.value = [{ value: '', label: `全部学期（${courses.length} 门配课）` }, ...options]
}

onMounted(loadTerms)

const result = computed(() => {
  const s = summary.value || {}
  return {
    total: s.total ?? 0,
    scheduled: s.success ?? 0,
    conflicts: s.conflict ?? 0,
    unscheduled: s.unassigned ?? 0,
    successRate: s.successRate ?? 0,
    cost: s.cost ?? '-',
    duration: s.duration ?? '-',
    tasks: s.tasks || []
  }
})

const filteredTasks = computed(() => {
  const list = result.value.tasks
  if (taskFilter.value === 'ALL') return list
  if (taskFilter.value === 'SCHEDULED') return list.filter((t) => t.status === 'SCHEDULED')
  return list.filter((t) => t.status !== 'SCHEDULED')
})

const stat = defineComponent({
  props: { label: String, value: [String, Number], color: String },
  setup(props) {
    return () =>
      h('div', { class: 'stat-box' }, [
        h('div', { class: 'stat-value', style: { color: props.color } }, String(props.value)),
        h('div', { class: 'stat-label' }, props.label)
      ])
  }
})

async function viewConflicts(task) {
  if (!scheduleId.value) return
  const pairs = await scheduleApi.conflicts(scheduleId.value)
  conflictRows.value = (pairs || [])
    .filter((p) => p.a.courseId === task.courseId || p.b.courseId === task.courseId)
    .map((p) => {
      const other = p.a.courseId === task.courseId ? p.b : p.a
      return {
        courseName: other.courseName,
        courseCode: other.courseCode,
        teacherName: other.teacherName,
        classroomName: other.classroomName,
        timeLabel: other.timeLabel,
        types: p.types
      }
    })
  conflictCourse.value = task.courseName
  conflictDialog.value = true
}

async function generate() {
  if (!form.name) return ElMessage.warning('请输入方案名称')
  running.value = true
  try {
    const data = await scheduleApi.generate({ name: form.name, term: form.term || null })
    summary.value = data.summary
    scheduleId.value = data.schedule?.id ?? null
    // 把本次生成的方案设为生效方案，课表可视化会直接展示它
    if (data.schedule?.id) await scheduleApi.setDefault(data.schedule.id)
    const s = data.summary || {}
    ElMessage.success(`排课完成：共 ${s.total ?? 0} 个任务，成功 ${s.success ?? 0}，冲突 ${s.conflict ?? 0}，未排 ${s.unassigned ?? 0}`)
  } finally {
    running.value = false
  }
}
</script>

<style scoped>
.desc {
  color: #909399;
  font-size: 13px;
  line-height: 1.8;
}

.stat-box {
  text-align: center;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.stat-value {
  font-size: 26px;
  font-weight: 700;
}

.stat-label {
  color: #909399;
  font-size: 13px;
  margin-top: 4px;
}

.reasons {
  margin-top: 16px;
}

.reasons-title {
  font-weight: 600;
  margin-bottom: 8px;
}

.term-tip {
  color: #909399;
  font-size: 12px;
  line-height: 1.6;
  margin-top: 4px;
}
</style>
