<template>
  <div class="page-container">
    <el-card>
      <div class="table-toolbar">
        <el-input v-model="query.keyword" placeholder="搜索用户名/姓名" clearable style="width: 240px" @keyup.enter="applyPage" />
        <el-select v-model="query.role" placeholder="角色" clearable style="width: 130px" @change="applyPage">
          <el-option v-for="r in ROLES" :key="r.value" :label="r.label" :value="r.value" />
        </el-select>
        <el-button type="primary" @click="load">查询</el-button>
        <el-button type="primary" :icon="Plus" @click="openAdd">新增用户</el-button>
      </div>

      <el-table v-loading="loading" :data="list" border stripe>
        <el-table-column type="index" label="#" width="60" />
        <el-table-column prop="username" label="用户名" width="150" />
        <el-table-column prop="realName" label="姓名" width="150" />
        <el-table-column label="角色" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ roleLabel(row.role) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="班级" width="150">
          <template #default="{ row }">{{ classLabel(row.classId) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-switch :model-value="row.status === 1" :disabled="row.role === 'admin'" @change="(v) => toggleStatus(row, v)" />
          </template>
        </el-table-column>
        <el-table-column prop="lastLoginAt" label="最近登录" width="190" />
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="warning" @click="resetPassword(row)">重置密码</el-button>
            <el-button link type="danger" @click="onRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination v-model:current-page="query.page" v-model:page-size="query.size" :total="total" :page-sizes="[10, 20, 50]" layout="total, sizes, prev, pager, next" @current-change="applyPage" @size-change="applyPage" />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑用户' : '新增用户'" width="480px" @closed="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" :disabled="!!form.id" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="姓名" prop="realName">
          <el-input v-model="form.realName" placeholder="请输入姓名" />
        </el-form-item>
        <el-form-item v-if="!form.id" label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="请输入初始密码" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="form.role" placeholder="请选择角色" style="width: 100%" :disabled="editingAdmin">
            <el-option v-for="r in ROLES" :key="r.value" :label="r.label" :value="r.value" />
          </el-select>
          <div v-if="editingAdmin" class="form-tip">管理员账号不可禁用或改为其他角色</div>
        </el-form-item>
        <el-form-item v-if="form.role === 'student'" label="所属班级">
          <el-select v-model="form.classId" placeholder="请选择行政班" style="width: 100%" filterable>
            <el-option v-for="c in classes" :key="c.id" :label="`${c.name}（${c.code}）`" :value="c.id" />
          </el-select>
          <div class="form-tip">学生必须归属行政班，否则无法导入个人课表</div>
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
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { userApi } from '@/api/system'
import { classApi } from '@/api/org'
import { toList } from '@/api/helper'

const ROLES = [
  { value: 'admin', label: '管理员' },
  { value: 'teacher', label: '教师' },
  { value: 'student', label: '学生' }
]
const roleLabel = (code) => ROLES.find((r) => r.value === code)?.label || code || '-'

const loading = ref(false)
const saving = ref(false)
const list = ref([])
const allRows = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const formRef = ref()
const editingAdmin = ref(false)
const classes = ref([])
const classLabel = (id) => classes.value.find((c) => c.id === id)?.name || '-'

const query = reactive({ page: 1, size: 10, keyword: '', role: '' })
const form = reactive({ username: '', realName: '', password: '', role: 'teacher', status: 1, classId: null })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  realName: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入初始密码', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

function applyPage() {
  const kw = (query.keyword || '').trim()
  const rows = allRows.value.filter((x) => {
    if (query.role && x.role !== query.role) return false
    if (!kw) return true
    return `${x.username || ''}${x.realName || ''}`.includes(kw)
  })
  total.value = rows.length
  const start = (query.page - 1) * query.size
  list.value = rows.slice(start, start + query.size)
}

async function load() {
  loading.value = true
  try {
    const [users, cls] = await Promise.all([userApi.list(), classApi.list()])
    allRows.value = toList(users)
    classes.value = toList(cls)
    applyPage()
  } finally {
    loading.value = false
  }
}

function openAdd() {
  editingAdmin.value = false
  Object.assign(form, { username: '', realName: '', password: '', role: 'teacher', status: 1, classId: null, id: undefined })
  dialogVisible.value = true
}

function openEdit(row) {
  editingAdmin.value = row.role === 'admin'
  Object.assign(form, {
    username: row.username, realName: row.realName, role: row.role,
    password: '', status: row.status ?? 1, classId: row.classId ?? null, id: row.id
  })
  dialogVisible.value = true
}

function resetForm() {
  formRef.value?.clearValidate()
}

async function submit() {
  await formRef.value.validate()
  if (form.role === 'student' && !form.classId) {
    ElMessage.error('请选择学生所属行政班')
    return
  }
  saving.value = true
  try {
    if (form.id) {
      await userApi.update(form.id, {
        username: form.username, realName: form.realName, role: form.role,
        status: form.status, classId: form.role === 'student' ? form.classId : null
      })
      ElMessage.success('修改成功')
    } else {
      await userApi.create({
        username: form.username, realName: form.realName, role: form.role, password: form.password,
        classId: form.role === 'student' ? form.classId : null
      })
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function toggleStatus(row, val) {
  await userApi.updateStatus(row.id, val ? 1 : 0)
  row.status = val ? 1 : 0
  ElMessage.success(val ? '已启用' : '已禁用')
}

async function resetPassword(row) {
  const { value } = await ElMessageBox.prompt(`为用户「${row.realName || row.username}」设置新密码`, '重置密码', {
    inputType: 'password',
    inputPattern: /^.{6,}$/,
    inputErrorMessage: '密码至少 6 位'
  })
  await userApi.resetPassword(row.id, value)
  ElMessage.success('重置成功')
}

async function onRemove(row) {
  await ElMessageBox.confirm(`确认删除用户「${row.realName || row.username}」？`, '提示', { type: 'warning' })
  await userApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(load)
</script>

<style scoped>
.form-tip {
  font-size: 12px;
  color: #909399;
  line-height: 1.6;
  margin-top: 2px;
}
</style>
