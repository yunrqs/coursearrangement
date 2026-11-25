<template>
  <div class="page-container">
    <el-card>
      <div class="search-bar">
        <el-form :inline="true">
          <el-form-item label="学期">
            <el-input v-model="query.semester" placeholder="如 2025-2026-1" clearable style="width: 160px" @keyup.enter="load" />
          </el-form-item>
          <el-form-item label="班级">
            <el-select v-model="query.classId" clearable placeholder="全部" style="width: 160px">
              <el-option v-for="c in classes" :key="c.id" :label="c.name" :value="c.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="教师">
            <el-select v-model="query.teacherId" clearable placeholder="全部" style="width: 140px">
              <el-option v-for="t in teachers" :key="t.id" :label="t.name" :value="t.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="课程">
            <el-select v-model="query.courseId" clearable placeholder="全部" style="width: 140px">
              <el-option v-for="c in courses" :key="c.id" :label="c.name" :value="c.id" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="load">查询</el-button>
            <el-button @click="resetQuery">重置</el-button>
          </el-form-item>
        </el-form>
      </div>

      <div class="table-toolbar">
        <el-button type="primary" :icon="Plus" @click="openAdd">新增任务</el-button>
        <el-button :icon="Download" @click="downloadTemplate">下载模板</el-button>
        <el-upload action="#" :show-file-list="false" :before-upload="handleImport" accept=".xlsx,.xls,.csv">
          <el-button :icon="Upload">导入 Excel</el-button>
        </el-upload>
        <el-button :icon="Upload" @click="exportExcel">导出</el-button>
      </div>

      <el-table v-loading="loading" :data="list" border stripe>
        <el-table-column prop="semester" label="学期" width="130" />
        <el-table-column prop="courseName" label="课程" width="120" />
        <el-table-column prop="teacherName" label="任课教师" width="110" />
        <el-table-column prop="className" label="授课班级" width="130" />
        <el-table-column prop="weeklyHours" label="周学时" width="90" />
        <el-table-column label="优先级" width="90">
          <template #default="{ row }">
            <el-tag size="small" :type="row.priority === 1 ? 'danger' : row.priority === 2 ? 'warning' : 'info'">{{ row.priority }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="连堂" width="80">
          <template #default="{ row }">
            <el-tag v-if="row.needContinuous" size="small" type="success">是</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" show-overflow-tooltip />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="onRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination v-model:current-page="query.page" v-model:page-size="query.size" :total="total" :page-sizes="[10, 20, 50]" layout="total, sizes, prev, pager, next" @current-change="load" @size-change="load" />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑课程任务' : '新增课程任务'" width="620px" @closed="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
        <el-form-item label="学期" prop="semester"><el-input v-model="form.semester" placeholder="如 2025-2026-1" /></el-form-item>
        <el-form-item label="课程" prop="courseId">
          <el-select v-model="form.courseId" placeholder="请选择课程" style="width: 100%">
            <el-option v-for="c in courses" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="任课教师" prop="teacherId">
          <el-select v-model="form.teacherId" placeholder="请选择教师" style="width: 100%">
            <el-option v-for="t in teachers" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="授课班级" prop="classId">
          <el-select v-model="form.classId" placeholder="请选择班级" style="width: 100%">
            <el-option v-for="c in classes" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="周学时" prop="weeklyHours">
          <el-input-number v-model="form.weeklyHours" :min="1" :max="12" style="width: 100%" />
        </el-form-item>
        <el-form-item label="优先级" prop="priority">
          <el-input-number v-model="form.priority" :min="1" :max="5" style="width: 100%" />
        </el-form-item>
        <el-form-item label="需连堂" prop="needContinuous">
          <el-switch v-model="form.needContinuous" />
        </el-form-item>
        <el-form-item label="固定时间" prop="fixedSlots">
          <SlotsSelect v-model="form.fixedSlots" />
        </el-form-item>
        <el-form-item label="禁排时间" prop="forbiddenSlots">
          <SlotsSelect v-model="form.forbiddenSlots" />
        </el-form-item>
        <el-form-item label="备注" prop="remark"><el-input v-model="form.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Download, Upload } from '@element-plus/icons-vue'
import SlotsSelect from '@/components/SlotsSelect.vue'
import { coursePlanApi } from '@/api/course-plan'
import { courseApi, teacherApi } from '@/api/base'
import { classApi } from '@/api/org'

const loading = ref(false)
const saving = ref(false)
const list = ref([])
const total = ref(0)
const courses = ref([])
const teachers = ref([])
const classes = ref([])
const dialogVisible = ref(false)
const formRef = ref()

const query = reactive({ page: 1, size: 10, semester: '', classId: '', teacherId: '', courseId: '' })
const form = reactive({ semester: '', courseId: '', teacherId: '', classId: '', weeklyHours: 2, priority: 2, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' })
const rules = {
  semester: [{ required: true, message: '请输入学期', trigger: 'blur' }],
  courseId: [{ required: true, message: '请选择课程', trigger: 'change' }],
  teacherId: [{ required: true, message: '请选择教师', trigger: 'change' }],
  classId: [{ required: true, message: '请选择班级', trigger: 'change' }]
}

async function load() {
  loading.value = true
  try {
    const params = { page: query.page, size: query.size }
    ;['semester', 'classId', 'teacherId', 'courseId'].forEach((k) => {
      if (query[k] !== '' && query[k] != null) params[k] = query[k]
    })
    const data = await coursePlanApi.list(params)
    list.value = data.list || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

function resetQuery() {
  Object.assign(query, { page: 1, size: 10, semester: '', classId: '', teacherId: '', courseId: '' })
  load()
}

function openAdd() {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, { semester: query.semester || '2025-2026-1', courseId: '', teacherId: '', classId: '', weeklyHours: 2, priority: 2, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' })
  dialogVisible.value = true
}

function openEdit(row) {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, { ...row, fixedSlots: row.fixedSlots || [], forbiddenSlots: row.forbiddenSlots || [] })
  dialogVisible.value = true
}

function resetForm() {
  formRef.value?.clearValidate()
}

async function submit() {
  await formRef.value.validate()
  saving.value = true
  try {
    if (form.id) {
      await coursePlanApi.update(form.id, { ...form })
      ElMessage.success('修改成功')
    } else {
      await coursePlanApi.create({ ...form })
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function onRemove(row) {
  await ElMessageBox.confirm(`确认删除「${row.courseName} - ${row.className}」？`, '提示', { type: 'warning' })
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
  const res = await coursePlanApi.template()
  saveBlob(res, '课程计划导入模板.csv')
}

async function exportExcel() {
  const res = await coursePlanApi.exportExcel({ semester: query.semester })
  saveBlob(res, '课程计划导出.csv')
}

async function handleImport(file) {
  const fd = new FormData()
  fd.append('file', file)
  const data = await coursePlanApi.import(fd)
  ElMessage.success(`导入完成：成功 ${data.success} 条，失败 ${data.failed} 条`)
  load()
  return false
}

onMounted(async () => {
  load()
  const [c, t, k] = await Promise.all([
    courseApi.list({ all: 1 }),
    teacherApi.list({ all: 1 }),
    classApi.list({ all: 1 })
  ])
  courses.value = c
  teachers.value = t
  classes.value = k
})
</script>
