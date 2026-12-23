<template>
  <div class="page-container">
    <el-card>
      <div class="search-bar">
        <el-form :inline="true">
          <el-form-item label="学期">
            <el-input v-model="query.term" placeholder="如 2025-2026-1" clearable style="width: 160px" @keyup.enter="search" />
          </el-form-item>
          <el-form-item label="班级">
            <el-select v-model="query.classId" clearable placeholder="全部" style="width: 180px">
              <el-option v-for="c in classes" :key="c.id" :label="c.name" :value="c.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="教师">
            <el-select v-model="query.teacherId" clearable placeholder="全部" style="width: 150px">
              <el-option v-for="t in teachers" :key="t.id" :label="t.name" :value="t.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="课程">
            <el-input v-model="query.keyword" placeholder="课程名称/编号" clearable style="width: 160px" @keyup.enter="search" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="search">查询</el-button>
            <el-button @click="resetQuery">重置</el-button>
          </el-form-item>
        </el-form>
      </div>

      <div class="table-toolbar">
        <el-button v-if="canWrite" type="primary" :icon="Plus" @click="openAdd">新增配课</el-button>
        <el-button v-if="canWrite" :icon="Download" @click="downloadTemplate">下载模板</el-button>
        <el-upload v-if="canWrite" action="#" :show-file-list="false" :before-upload="handleImport" accept=".xlsx">
          <el-button :icon="Upload">导入配课模板</el-button>
        </el-upload>
        <el-upload v-if="canWrite" action="#" :show-file-list="false" :before-upload="importClassTimetable" accept=".xls,.xlsx">
          <el-button type="success" :icon="Document">导入班级课表(.xls)</el-button>
        </el-upload>
        <el-button :icon="Download" @click="exportExcel">导出</el-button>
      </div>

      <el-table v-loading="loading" :data="list" border stripe>
        <el-table-column prop="term" label="学期" width="130" />
        <el-table-column prop="name" label="课程" width="140" />
        <el-table-column prop="code" label="编号" width="110" />
        <el-table-column prop="teacherName" label="任课教师" width="110" />
        <el-table-column prop="className" label="授课班级" width="160" />
        <el-table-column prop="weeklyHours" label="周节数" width="90" />
        <el-table-column prop="totalHours" label="总学时" width="90">
          <template #default="{ row }">{{ row.totalHours ?? '-' }}</template>
        </el-table-column>
        <el-table-column prop="needRoomType" label="场地要求" width="110">
          <template #default="{ row }">{{ row.needRoomType || '不限' }}</template>
        </el-table-column>
        <el-table-column label="连堂" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.needContinuous" size="small" type="success">{{ row.continuousSize }} 连堂</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="priorityLevel" label="优先级" width="90" />
        <el-table-column v-if="canWrite" label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="onRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination v-model:current-page="query.page" v-model:page-size="query.size" :total="total" :page-sizes="[10, 20, 50]" layout="total, sizes, prev, pager, next" @current-change="applyPage" @size-change="applyPage" />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑配课' : '新增配课'" width="620px" @closed="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
        <el-form-item label="学期" prop="term"><el-input v-model="form.term" placeholder="如 2025-2026-1" /></el-form-item>
        <el-form-item label="课程名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="课程编号" prop="code"><el-input v-model="form.code" /></el-form-item>
        <el-form-item label="任课教师" prop="teacherId">
          <el-select v-model="form.teacherId" placeholder="请选择教师" style="width: 100%">
            <el-option v-for="t in teachers" :key="t.id" :label="`${t.name}（${t.code}）`" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="授课班级" prop="classId">
          <el-select v-model="form.classId" placeholder="请选择班级" style="width: 100%">
            <el-option v-for="c in classes" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="周节数" prop="weeklyHours">
          <el-input-number v-model="form.weeklyHours" :min="1" :max="12" style="width: 100%" />
        </el-form-item>
        <el-form-item label="总学时" prop="totalHours">
          <el-input-number v-model="form.totalHours" :min="1" :max="200" style="width: 100%" />
          <div class="term-tip">排课时按「总学时 ÷ 学期周数」折算每周节数</div>
        </el-form-item>
        <el-form-item label="场地要求" prop="needRoomType">
          <el-select v-model="form.needRoomType" clearable placeholder="不限制" style="width: 100%">
            <el-option v-for="t in roomTypes" :key="t" :label="t" :value="t" />
          </el-select>
        </el-form-item>
        <el-form-item label="优先级" prop="priorityLevel">
          <el-input-number v-model="form.priorityLevel" :min="0" :max="5" style="width: 100%" />
        </el-form-item>
        <el-form-item label="是否连堂">
          <el-switch v-model="form.needContinuous" />
          <el-input-number v-if="form.needContinuous" v-model="form.continuousSize" :min="2" :max="4" style="width: 140px; margin-left: 12px" />
        </el-form-item>
        <el-form-item label="固定时间">
          <el-switch v-model="form.needFixedTime" />
          <template v-if="form.needFixedTime">
            <el-select v-model="form.fixedWeekday" placeholder="星期" style="width: 110px; margin-left: 12px">
              <el-option v-for="w in 5" :key="w" :label="`周${WEEK[w - 1]}`" :value="w" />
            </el-select>
            <el-select v-model="form.fixedPeriod" placeholder="起始节次" style="width: 120px; margin-left: 8px">
              <el-option v-for="p in 8" :key="p" :label="`第${p}节`" :value="p" />
            </el-select>
          </template>
        </el-form-item>
        <el-form-item label="固定教室">
          <el-switch v-model="form.needFixedRoom" />
          <el-select v-if="form.needFixedRoom" v-model="form.fixedRoomId" placeholder="选择教室" style="width: 220px; margin-left: 12px">
            <el-option v-for="r in classrooms" :key="r.id" :label="`${r.name}（${r.roomType}）`" :value="r.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Download, Upload, Document } from '@element-plus/icons-vue'
import { coursePlanApi } from '@/api/course-plan'
import { teacherApi, classroomApi } from '@/api/base'
import { classApi } from '@/api/org'
import { toList } from '@/api/helper'
import { useUserStore } from '@/store/user'

const WEEK = ['一', '二', '三', '四', '五', '六', '日']
const roomTypes = ['普通', '机房', '实验室', '体育馆']
const userStore = useUserStore()
const canWrite = computed(() => userStore.can('course:manage'))

const loading = ref(false)
const saving = ref(false)
const list = ref([])
const allRows = ref([])
const total = ref(0)
const teachers = ref([])
const classes = ref([])
const classrooms = ref([])
const dialogVisible = ref(false)
const formRef = ref()

const query = reactive({ page: 1, size: 10, term: '', classId: '', teacherId: '', keyword: '' })

const emptyForm = () => ({
  term: '2025-2026-1', name: '', code: '', teacherId: null, classId: null,
  weeklyHours: 2, totalHours: null, needRoomType: '', priorityLevel: 0, needContinuous: false, continuousSize: 2,
  needFixedTime: false, fixedWeekday: null, fixedPeriod: null, needFixedRoom: false, fixedRoomId: null
})
const form = reactive(emptyForm())
const rules = {
  term: [{ required: true, message: '请输入学期', trigger: 'blur' }],
  name: [{ required: true, message: '请输入课程名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入课程编号', trigger: 'blur' }],
  teacherId: [{ required: true, message: '请选择教师', trigger: 'change' }],
  classId: [{ required: true, message: '请选择班级', trigger: 'change' }]
}

function applyPage() {
  total.value = allRows.value.length
  const start = (query.page - 1) * query.size
  list.value = allRows.value.slice(start, start + query.size)
}

async function load() {
  loading.value = true
  try {
    const params = {}
    if (query.term) params.term = query.term
    if (query.classId) params.class_id = query.classId
    if (query.teacherId) params.teacher_id = query.teacherId
    if (query.keyword) params.keyword = query.keyword
    allRows.value = toList(await coursePlanApi.list(params))
    query.page = 1
    applyPage()
  } finally {
    loading.value = false
  }
}

function search() {
  load()
}

function resetQuery() {
  Object.assign(query, { page: 1, size: 10, term: '', classId: '', teacherId: '', keyword: '' })
  load()
}

function openAdd() {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, emptyForm())
  dialogVisible.value = true
}

function openEdit(row) {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, {
    ...emptyForm(),
    ...row,
    needRoomType: row.needRoomType || '',
    needFixedTime: !!row.needFixedTime,
    needFixedRoom: !!row.needFixedRoom
  })
  dialogVisible.value = true
}

function resetForm() {
  formRef.value?.clearValidate()
}

async function submit() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = {
      term: form.term,
      name: form.name,
      code: form.code,
      teacherId: form.teacherId,
      classId: form.classId,
      weeklyHours: form.weeklyHours,
      totalHours: form.totalHours || null,
      needRoomType: form.needRoomType || null,
      priorityLevel: form.priorityLevel,
      needContinuous: !!form.needContinuous,
      continuousSize: form.continuousSize || 2,
      needFixedTime: !!form.needFixedTime,
      fixedWeekday: form.needFixedTime ? form.fixedWeekday : null,
      fixedPeriod: form.needFixedTime ? form.fixedPeriod : null,
      needFixedRoom: !!form.needFixedRoom,
      fixedRoomId: form.needFixedRoom ? form.fixedRoomId : null
    }
    if (form.id) {
      await coursePlanApi.update(form.id, payload)
      ElMessage.success('修改成功')
    } else {
      await coursePlanApi.create(payload)
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function onRemove(row) {
  await ElMessageBox.confirm(`确认删除「${row.name} - ${row.className || row.classId}」？`, '提示', { type: 'warning' })
  await coursePlanApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

function saveBlob(res, filename) {
  const blob = res instanceof Blob ? res : new Blob([res])
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = filename
  link.click()
  URL.revokeObjectURL(link.href)
}

async function downloadTemplate() {
  saveBlob(await coursePlanApi.template(), '课程计划导入模板.xlsx')
}

async function exportExcel() {
  const params = {}
  if (query.term) params.term = query.term
  saveBlob(await coursePlanApi.exportExcel(params), '课程计划导出.xlsx')
}

async function handleImport(file) {
  const fd = new FormData()
  fd.append('file', file)
  const data = await coursePlanApi.import(fd)
  ElMessage.success(`导入完成：成功 ${data.created ?? 0} 条，失败 ${data.failed ?? 0} 条`)
  load()
  return false
}

// 导入教务系统导出的班级课表：仅提取课程进入课程计划，不生成课表
async function importClassTimetable(file) {
  const fd = new FormData()
  fd.append('file', file)
  try {
    const data = await coursePlanApi.importClassTimetable(fd)
    const lines = [
      `班级：<b>${data.classCode}</b>　学期：<b>${data.term || '未识别'}</b>`,
      `解析课程条目：<b>${data.totalEntries}</b> 条，提取配课：<b>${data.coursesCreated}</b> 门`,
      `新增教师 ${data.teachersCreated}、教室 ${data.classroomsCreated}、时间段 ${data.timeslotsCreated}`,
      `课程已进入「课程计划」，请在「排课管理」中点击排课生成课表`,
      data.skipped?.length ? `跳过 ${data.skipped.length} 条（格式无法识别）` : '无跳过条目'
    ]
    ElMessageBox.alert(lines.join('<br/>'), '班级课表导入完成', {
      dangerouslyUseHTMLString: true,
      confirmButtonText: '知道了'
    })
    load()
  } catch (e) {
    // 错误提示已由请求拦截器统一处理
  }
  return false
}

onMounted(async () => {
  load()
  const [t, k, r] = await Promise.all([teacherApi.list(), classApi.list(), classroomApi.list()])
  teachers.value = toList(t)
  classes.value = toList(k)
  classrooms.value = toList(r)
})
</script>
