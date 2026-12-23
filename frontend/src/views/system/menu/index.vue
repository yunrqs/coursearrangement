<template>
  <div class="page-container">
    <el-card>
      <div class="table-toolbar">
        <el-button type="primary" :icon="Plus" @click="openAdd">新增菜单</el-button>
        <span class="tip">目录与菜单同为 menu 类型，有子节点时前端按目录渲染</span>
      </div>
      <el-table v-loading="loading" :data="menuTree" row-key="id" border default-expand-all :tree-props="{ children: 'children' }">
        <el-table-column prop="name" label="名称" width="180" />
        <el-table-column prop="code" label="标识" width="160" />
        <el-table-column prop="icon" label="图标" width="110" />
        <el-table-column prop="routePath" label="路由路径" width="170" />
        <el-table-column prop="componentPath" label="组件" show-overflow-tooltip />
        <el-table-column label="类型" width="90">
          <template #default="{ row }">
            <el-tag size="small" :type="row.type === 'button' ? 'warning' : 'success'">{{ row.type === 'button' ? '按钮' : '菜单' }}</el-tag>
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

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑菜单' : '新增菜单'" width="540px" @closed="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="父级菜单" prop="parentId">
          <el-select v-model="form.parentId" clearable placeholder="不选则为顶级" style="width: 100%">
            <el-option v-for="m in flatMenus" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="标识" prop="code"><el-input v-model="form.code" placeholder="如 system-user" /></el-form-item>
        <el-form-item label="类型" prop="type">
          <el-radio-group v-model="form.type">
            <el-radio value="menu">菜单/目录</el-radio>
            <el-radio value="button">按钮</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="路由路径" prop="routePath"><el-input v-model="form.routePath" placeholder="如 /system/user" /></el-form-item>
        <el-form-item label="组件路径" prop="componentPath"><el-input v-model="form.componentPath" placeholder="如 system/user/index" /></el-form-item>
        <el-form-item label="图标" prop="icon"><el-input v-model="form.icon" placeholder="Element 图标名" /></el-form-item>
        <el-form-item label="功能点编码" prop="permissionCode"><el-input v-model="form.permissionCode" placeholder="如 system:user:manage" /></el-form-item>
        <el-form-item label="排序" prop="sortNo"><el-input-number v-model="form.sortNo" :min="0" /></el-form-item>
        <el-form-item label="隐藏">
          <el-switch v-model="form.isHidden" />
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
import { Plus } from '@element-plus/icons-vue'
import { menuApi } from '@/api/system'
import { toList, buildTree } from '@/api/helper'

const loading = ref(false)
const saving = ref(false)
const menus = ref([])
const menuTree = ref([])
const dialogVisible = ref(false)
const formRef = ref()

const flatMenus = computed(() => menus.value.filter((m) => m.type !== 'button'))
const emptyForm = () => ({
  parentId: null, name: '', code: '', type: 'menu', routePath: '',
  componentPath: '', icon: '', permissionCode: '', sortNo: 0, isHidden: false
})
const form = reactive(emptyForm())
const rules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入标识', trigger: 'blur' }]
}

async function load() {
  loading.value = true
  try {
    menus.value = toList(await menuApi.list())
    menuTree.value = buildTree(menus.value)
  } finally {
    loading.value = false
  }
}

function openAdd() {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, emptyForm())
  dialogVisible.value = true
}

function openEdit(row) {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, emptyForm(), {
    parentId: row.parentId || null,
    name: row.name,
    code: row.code,
    type: row.type || 'menu',
    routePath: row.routePath || '',
    componentPath: row.componentPath || '',
    icon: row.icon || '',
    permissionCode: row.permissionCode || '',
    sortNo: row.sortNo || 0,
    isHidden: !!row.isHidden,
    id: row.id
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
      parentId: form.parentId || null,
      name: form.name,
      code: form.code,
      type: form.type,
      routePath: form.routePath || null,
      componentPath: form.componentPath || null,
      icon: form.icon || null,
      permissionCode: form.permissionCode || null,
      sortNo: form.sortNo || 0,
      isHidden: !!form.isHidden
    }
    if (form.id) {
      await menuApi.update(form.id, payload)
      ElMessage.success('修改成功')
    } else {
      await menuApi.create(payload)
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function onRemove(row) {
  await ElMessageBox.confirm(`确认删除菜单「${row.name}」？`, '提示', { type: 'warning' })
  await menuApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(load)
</script>

<style scoped>
.tip {
  color: #909399;
  font-size: 13px;
  margin-left: 8px;
}
</style>
