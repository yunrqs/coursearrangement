<template>
  <div class="page-container">
    <el-card>
      <div class="table-toolbar">
        <el-button type="primary" :icon="Plus" @click="openAdd">新增角色</el-button>
      </div>
      <el-table v-loading="loading" :data="list" border stripe>
        <el-table-column type="index" label="#" width="60" />
        <el-table-column prop="name" label="角色名称" width="160" />
        <el-table-column prop="code" label="标识" width="160" />
        <el-table-column label="数据范围" width="140">
          <template #default="{ row }">{{ scopeLabel(row.dataScope) }}</template>
        </el-table-column>
        <el-table-column prop="sortNo" label="排序" width="100" />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="primary" @click="openAssign(row)">分配权限</el-button>
            <el-button link type="danger" @click="onRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑角色' : '新增角色'" width="460px" @closed="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="角色名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="标识" prop="code"><el-input v-model="form.code" placeholder="如 admin" /></el-form-item>
        <el-form-item label="数据范围" prop="dataScope">
          <el-select v-model="form.dataScope" style="width: 100%">
            <el-option label="全部数据" :value="1" />
            <el-option label="本校区" :value="2" />
            <el-option label="仅本人" :value="3" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="assignVisible" :title="`分配权限 - ${currentRole?.name || ''}`" width="580px">
      <el-tabs>
        <el-tab-pane label="菜单">
          <el-tree ref="menuTreeRef" :data="menuTree" show-checkbox node-key="id" :props="{ label: 'name', children: 'children' }" default-expand-all />
        </el-tab-pane>
        <el-tab-pane label="功能点">
          <el-checkbox-group v-model="checkedPerms">
            <el-checkbox v-for="p in permissions" :key="p.id" :value="p.id" style="display: block">{{ p.name }}（{{ p.code }}）</el-checkbox>
          </el-checkbox-group>
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button @click="assignVisible = false">取消</el-button>
        <el-button type="primary" :loading="assigning" @click="saveAssign">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { roleApi, menuApi, permissionApi } from '@/api/system'
import { toList, buildTree } from '@/api/helper'

const loading = ref(false)
const saving = ref(false)
const assigning = ref(false)
const list = ref([])
const menus = ref([])
const permissions = ref([])
const menuTree = ref([])
const dialogVisible = ref(false)
const assignVisible = ref(false)
const formRef = ref()
const menuTreeRef = ref()
const currentRole = ref(null)
const checkedPerms = ref([])

const scopeLabel = (v) => ({ 1: '全部数据', 2: '本校区', 3: '仅本人' }[v] || '-')

const form = reactive({ name: '', code: '', dataScope: 1 })
const rules = {
  name: [{ required: true, message: '请输入角色名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入标识', trigger: 'blur' }]
}

async function load() {
  loading.value = true
  try {
    list.value = toList(await roleApi.list())
  } finally {
    loading.value = false
  }
}

function openAdd() {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, { name: '', code: '', dataScope: 1 })
  dialogVisible.value = true
}

function openEdit(row) {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, { name: row.name, code: row.code, dataScope: row.dataScope || 1, id: row.id })
  dialogVisible.value = true
}

function resetForm() {
  formRef.value?.clearValidate()
}

async function submit() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = { name: form.name, code: form.code, dataScope: form.dataScope }
    if (form.id) {
      await roleApi.update(form.id, payload)
      ElMessage.success('修改成功')
    } else {
      await roleApi.create(payload)
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function openAssign(row) {
  currentRole.value = row
  checkedPerms.value = []
  assignVisible.value = true
  const [rolePerms, roleMenus] = await Promise.all([roleApi.getPermissions(row.id), roleApi.getMenus(row.id)])
  checkedPerms.value = rolePerms.permissionIds || []
  await nextTick()
  menuTreeRef.value?.setCheckedKeys(roleMenus.menuIds || [])
}

async function saveAssign() {
  assigning.value = true
  try {
    const menuIds = menuTreeRef.value?.getCheckedKeys() || []
    await Promise.all([
      roleApi.assignMenus(currentRole.value.id, menuIds),
      roleApi.assignPermissions(currentRole.value.id, checkedPerms.value)
    ])
    ElMessage.success('分配成功')
    assignVisible.value = false
  } finally {
    assigning.value = false
  }
}

async function onRemove(row) {
  await ElMessageBox.confirm(`确认删除角色「${row.name}」？`, '提示', { type: 'warning' })
  await roleApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(async () => {
  load()
  const [m, p] = await Promise.all([menuApi.list(), permissionApi.list()])
  menus.value = toList(m)
  permissions.value = toList(p)
  menuTree.value = buildTree(menus.value)
})
</script>
