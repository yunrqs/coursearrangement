<template>
  <div class="page-container">
    <el-card>
      <div class="table-toolbar">
        <el-button type="primary" :icon="Plus" @click="openAdd">新增菜单</el-button>
      </div>
      <el-table v-loading="loading" :data="menus" row-key="id" border default-expand-all :tree-props="{ children: 'children' }">
        <el-table-column prop="name" label="名称" width="180" />
        <el-table-column prop="icon" label="图标" width="120" />
        <el-table-column prop="path" label="路由路径" width="180" />
        <el-table-column prop="component" label="组件" show-overflow-tooltip />
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="typeTag(row.type)">{{ typeText(row.type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="onRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑菜单' : '新增菜单'" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="父级菜单" prop="parentId">
          <el-select v-model="form.parentId" clearable placeholder="不选则为顶级" style="width: 100%">
            <el-option v-for="m in flatMenus" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="类型" prop="type">
          <el-radio-group v-model="form.type">
            <el-radio :value="1">目录</el-radio>
            <el-radio :value="2">菜单</el-radio>
            <el-radio :value="3">按钮</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="路由路径" prop="path"><el-input v-model="form.path" placeholder="如 /system/user" /></el-form-item>
        <el-form-item label="组件路径" prop="component"><el-input v-model="form.component" placeholder="如 system/user/index" /></el-form-item>
        <el-form-item label="图标" prop="icon"><el-input v-model="form.icon" placeholder="Element 图标名" /></el-form-item>
        <el-form-item label="权限标识" prop="permission"><el-input v-model="form.permission" /></el-form-item>
        <el-form-item label="排序" prop="sort"><el-input-number v-model="form.sort" :min="0" /></el-form-item>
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
import { Plus } from '@element-plus/icons-vue'
import { menuApi } from '@/api/system'

const loading = ref(false)
const saving = ref(false)
const menus = ref([])
const dialogVisible = ref(false)
const formRef = ref()

const form = reactive({ parentId: null, name: '', type: 2, path: '', component: '', icon: '', permission: '', sort: 0 })
const rules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  type: [{ required: true, message: '请选择类型', trigger: 'change' }]
}

const typeText = (t) => ({ 1: '目录', 2: '菜单', 3: '按钮' }[t] || '-')
const typeTag = (t) => ({ 1: 'warning', 2: 'success', 3: 'info' }[t] || '')

const flatMenus = computed(() => {
  const arr = []
  const walk = (list) => {
    list.forEach((m) => {
      arr.push({ id: m.id, name: m.name })
      walk(m.children || [])
    })
  }
  walk(menus.value)
  return arr
})

async function load() {
  loading.value = true
  try {
    menus.value = await menuApi.list({ all: 1 })
  } finally {
    loading.value = false
  }
}

function openAdd() {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, { parentId: null, name: '', type: 2, path: '', component: '', icon: '', permission: '', sort: 0 })
  dialogVisible.value = true
}

function openEdit(row) {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, { parentId: row.parentId || null, name: row.name, type: row.type, path: row.path, component: row.component, icon: row.icon, permission: row.permission, sort: row.sort || 0, id: row.id })
  dialogVisible.value = true
}

async function submit() {
  await formRef.value.validate()
  saving.value = true
  try {
    if (form.id) {
      await menuApi.update(form.id, { ...form })
      ElMessage.success('修改成功')
    } else {
      await menuApi.create({ ...form })
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function onRemove(row) {
  if (row.children && row.children.length) {
    ElMessage.warning('请先删除子菜单')
    return
  }
  await ElMessageBox.confirm(`确认删除菜单「${row.name}」？`, '提示', { type: 'warning' })
  await menuApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(load)
</script>
