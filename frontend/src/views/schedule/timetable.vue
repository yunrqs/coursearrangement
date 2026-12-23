<template>
  <div class="page-container">
    <el-card>
      <div class="search-bar">
        <el-form :inline="true">
          <el-form-item label="方案">
            <el-select v-model="planId" style="width: 220px" @change="loadItems">
              <el-option v-for="p in plans" :key="p.id" :label="p.name" :value="p.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="维度">
            <el-radio-group v-model="dimension" @change="onDimensionChange">
              <el-radio-button value="class">按班级</el-radio-button>
              <el-radio-button value="teacher">按教师</el-radio-button>
              <el-radio-button value="classroom">按教室</el-radio-button>
              <el-radio-button value="student">按学生</el-radio-button>
            </el-radio-group>
          </el-form-item>
          <template v-if="dimension === 'student'">
            <el-form-item label="班级">
              <el-select v-model="studentClassId" filterable style="width: 190px" @change="onStudentClassChange">
                <el-option v-for="c in classes" :key="c.id" :label="c.name" :value="c.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="学生">
              <el-select v-model="dimensionId" filterable style="width: 190px" @change="loadItems">
                <el-option v-for="s in classStudents" :key="s.id" :label="s.realName || s.username" :value="s.id" />
              </el-select>
            </el-form-item>
          </template>
          <el-form-item v-else label="对象">
            <el-select v-model="dimensionId" filterable style="width: 200px" @change="loadItems">
              <el-option v-for="o in dimensionOptions" :key="o.id" :label="o.name" :value="o.id" />
            </el-select>
          </el-form-item>
        </el-form>
      </div>

      <div class="table-toolbar">
        <el-tag type="success">成功 {{ summary.success }}</el-tag>
        <el-tag v-if="dimension !== 'class'" type="danger">冲突 {{ summary.conflict }}</el-tag>
        <el-tag type="info">未排 {{ summary.unassigned }}</el-tag>
        <el-tag type="warning">成功率 {{ (summary.successRate * 100).toFixed(1) }}%</el-tag>
        <span class="legend">
          {{ dimension === 'class' ? '班级课表为全班选课并集，不标注冲突' : '红色单元格表示冲突，点击单元格可人工调整' }}
        </span>
      </div>

      <ScheduleGrid :items="items" :editable="true" @cell-click="openAdjust" />
    </el-card>

    <el-dialog v-model="adjustVisible" title="人工调整" width="560px">
      <el-alert v-if="conflicts.length" type="error" :closable="false" style="margin-bottom: 12px">
        <div v-for="(c, i) in conflicts" :key="i">【{{ c.type || c.code }}】{{ c.message }}</div>
      </el-alert>
      <el-descriptions :column="2" border size="small" style="margin-bottom: 16px">
        <el-descriptions-item label="课程">{{ current?.courseName }}</el-descriptions-item>
        <el-descriptions-item label="教师">{{ current?.teacherName }}</el-descriptions-item>
        <el-descriptions-item label="班级">{{ current?.className }}</el-descriptions-item>
        <el-descriptions-item label="当前教室">{{ current?.classroomName }}</el-descriptions-item>
      </el-descriptions>
      <el-form label-width="90px">
        <el-form-item label="时间段">
          <el-select v-model="adjustForm.timeSlotId" filterable style="width: 100%">
            <el-option v-for="ts in timeslots" :key="ts.id" :label="slotLabel(ts)" :value="ts.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="教室">
          <el-select v-model="adjustForm.classroomId" filterable style="width: 100%">
            <el-option v-for="r in classrooms" :key="r.id" :label="`${r.name}（${r.type}，容量${r.capacity}）`" :value="r.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="adjustVisible = false">取消</el-button>
        <el-button @click="checkConflict">检测冲突</el-button>
        <el-button type="primary" :loading="saving" @click="save(false)">保存</el-button>
        <el-button v-if="conflicts.length" type="danger" :loading="saving" @click="save(true)">强制保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import ScheduleGrid from '@/components/ScheduleGrid.vue'
import { scheduleApi } from '@/api/schedule'
import { classroomApi } from '@/api/base'
import { classApi } from '@/api/org'
import { userApi } from '@/api/system'
import { teacherApi } from '@/api/base'
import { timeslotApi } from '@/api/timeslot'
import { toList } from '@/api/helper'

const WEEK = ['一', '二', '三', '四', '五', '六', '日']
const slotLabel = (ts) => `周${WEEK[ts.weekday - 1]} 第${ts.startPeriod}节`

const plans = ref([])
const planId = ref(null)
const dimension = ref('class')
const dimensionId = ref(null)
const items = ref([])
const summary = ref({ success: 0, conflict: 0, unassigned: 0, successRate: 0 })

const classes = ref([])
const teachers = ref([])
const classrooms = ref([])
const timeslots = ref([])
const students = ref([])
const studentClassId = ref(null)

const classStudents = computed(() =>
  students.value.filter((s) => s.classId === studentClassId.value)
)

const adjustVisible = ref(false)
const current = ref(null)
const conflicts = ref([])
const saving = ref(false)
const adjustForm = ref({ timeSlotId: null, classroomId: null })

const dimensionOptions = computed(() => {
  if (dimension.value === 'teacher') return teachers.value
  if (dimension.value === 'classroom') return classrooms.value
  return classes.value
})

async function loadItems() {
  if (!planId.value) return
  if (!dimensionId.value) {
    items.value = []
    return
  }
  const data = await scheduleApi.items(planId.value, { dimension: dimension.value, dimensionId: dimensionId.value })
  // 班级课表是全班选课并集，并行选修不应标注为冲突
  items.value = dimension.value === 'class'
    ? (data.list || []).map((it) => ({ ...it, conflict: false }))
    : data.list || []
  const s = await scheduleApi.summary(planId.value)
  summary.value = s
}

function onDimensionChange() {
  if (dimension.value === 'student') {
    studentClassId.value = classes.value.length ? classes.value[0].id : null
    onStudentClassChange()
    return
  }
  const opts = dimensionOptions.value
  dimensionId.value = opts.length ? opts[0].id : null
  loadItems()
}

function onStudentClassChange() {
  const list = classStudents.value
  dimensionId.value = list.length ? list[0].id : null
  loadItems()
}

function openAdjust(item) {
  current.value = item
  conflicts.value = item.conflict ? [{ code: '-', message: '当前条目存在冲突' }] : []
  const ts = timeslots.value.find((t) => t.weekday === item.weekday && t.startPeriod === item.startPeriod)
  adjustForm.value = { timeSlotId: ts?.id ?? null, classroomId: item.classroomId }
  adjustVisible.value = true
}

async function checkConflict() {
  const res = await scheduleApi.adjustItem(current.value.id, { timeSlotId: adjustForm.value.timeSlotId, classroomId: adjustForm.value.classroomId })
  conflicts.value = res.conflicts || []
  if (!conflicts.value.length) ElMessage.success('无冲突')
}

async function save(force) {
  saving.value = true
  try {
    const res = await scheduleApi.adjustItem(current.value.id, {
      timeSlotId: adjustForm.value.timeSlotId,
      classroomId: adjustForm.value.classroomId,
      force
    })
    conflicts.value = res.conflicts || []
    if (res.conflict && !force) {
      ElMessage.warning('存在冲突，请先处理或强制保存')
      return
    }
    ElMessage.success('调整成功')
    adjustVisible.value = false
    loadItems()
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  const [p, c, t, r, ts, us] = await Promise.all([
    scheduleApi.plans(),
    classApi.list({ all: 1 }),
    teacherApi.list({ all: 1 }),
    classroomApi.list({ all: 1 }),
    timeslotApi.list(),
    userApi.list()
  ])
  plans.value = p
  classes.value = c
  teachers.value = t
  classrooms.value = r
  timeslots.value = ts
  students.value = toList(us).filter((u) => u.role === 'student')
  const def = p.find((x) => x.isDefault) || p[0]
  planId.value = def?.id ?? null
  dimensionId.value = c.length ? c[0].id : null
  await loadItems()
})
</script>

<style scoped>
.legend {
  color: #909399;
  font-size: 13px;
  margin-left: auto;
}
</style>
