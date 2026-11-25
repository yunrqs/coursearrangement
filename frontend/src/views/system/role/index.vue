<template>
  <div class="page-container">
    <el-card>
      <div class="table-toolbar">
        <el-button type="primary" :icon="Plus" @click="openAdd">新增角色</el-button>
      </div>
      <el-table v-loading="loading" :data="list" border stripe>
        <el-table-column type="index" label="#" width="60" />
        <el-table-column prop="name" label="角色名称" width="140" />
        <el-table-column prop="code" label="标识" width="140" />
        <el-table-column label="类型" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.builtin" size="small" type="info">内置</el-tag>
            <el-tag v-else size="small" type="success">自定义</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="说明" show-overflow-tooltip />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="primary" @click="openAssign(row)">分配权限</el-button>
            <el-button link type="danger" :disabled="row.builtin" @click="onRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑角色' : '新增角色'" width="460px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="角色名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="标识" prop="code"><el-input v-model="form.code" placeholder="如 admin" /></el-form-item>
        <el-form-item label="说明" prop="remark"><el-input v-model="form.remark" type="textarea" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="assignVisible" :title="`分配权限 - ${currentRole?.name || ''}`" width="560px">
      <el-tabs>
        <el-tab-pane label="菜单">
          <el-tree ref="menuTreeRef" :data="menus" show-checkbox node-key="id" :props="{ label: 'name', children: 'children' }" default-expand-all />
        </el-tab-pane>
        <el-tab-pane label="权限点">
          <el-checkbox-group v-model="checkedPerms">
            <el-checkbox v-for="p in permissions" :key="p.id" :value="p.id" style="display: block">{{ p.name }}（{{ p.code }}）</el-checkbox>
          </el-checkbox-group>
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button @click="assignVisible = false">取消</el-button>
        <el-button type="primary" @click="saveAssign">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { roleApi, menuApi, permissionApi } from '@/api/system'

const loading = ref(false)
const saving = ref(false)
const list = ref([])
const menus = ref([])
const permissions = ref([])
const dialogVisible = ref(false)
const assignVisible = ref(false)
const formRef = ref()
const menuTreeRef = ref()
const currentRole = ref(null)
const checkedPerms = ref([])

const form = reactive({ name: '', code: '', remark: '' })
const rules = {
  name: [{ required: true, message: '请输入角色名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入标识', trigger: 'blur' }]
}

async function load() {
  loading.value = true
  try {
    list.value = await roleApi.list({ all: 1 })
  } finally {
    loading.value = false
  }
}

function openAdd() {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, { name: '', code: '', remark: '' })
  dialogVisible.value = true
}

function openEdit(row) {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, { name: row.name, code: row.code, remark: row.remark, id: row.id })
  dialogVisible.value = true
}

async function submit() {
  await formRef.value.validate()
  saving.value = true
  try {
    if (form.id) {
      await roleApi.update(form.id, { ...form })
      ElMessage.success('修改成功')
    } else {
      await roleApi.create({ ...form, builtin: false })
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

function openAssign(row) {
  currentRole.value = row
  checkedPerms.value = []
  assignVisible.value = true
}

async function saveAssign() {
  const menuIds = menuTreeRef.value?.getCheckedKeys() || []
  await roleApi.assign(currentRole.value.id, { menuIds, permissionIds: checkedPerms.value })
  ElMessage.success('分配成功')
  assignVisible.value = false
}

async function onRemove(row) {
  await ElMessageBox.confirm(`确认删除角色「${row.name}」？`, '提示', { type: 'warning' })
  await roleApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(async () => {
  load()
  menus.value = await menuApi.list({ all: 1 })
  permissions.value = await permissionApi.list({ all: 1 })
})
</script>
