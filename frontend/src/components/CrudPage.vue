<template>
  <div class="page-container">
    <el-card>
      <div class="table-toolbar">
        <el-input
          v-if="searchKey"
          v-model="query.keyword"
          :placeholder="`搜索${searchKey}`"
          clearable
          style="width: 240px"
          @keyup.enter="load"
        />
        <el-button type="primary" @click="load">查询</el-button>
        <el-button type="primary" :icon="Plus" @click="openAdd">新增</el-button>
      </div>

      <el-table v-loading="loading" :data="list" border stripe>
        <el-table-column type="index" label="#" width="60" />
        <el-table-column v-for="col in columns" :key="col.prop" :prop="col.prop" :label="col.label" :width="col.width" :formatter="col.formatter" show-overflow-tooltip />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="onRemove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="query.page"
          v-model:page-size="query.size"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="load"
          @size-change="load"
        />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑' : '新增'" width="540px" @closed="resetForm">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
        <el-form-item v-for="f in fields" :key="f.prop" :label="f.label" :prop="f.prop">
          <el-input v-if="f.type === 'input'" v-model="form[f.prop]" :placeholder="f.placeholder || `请输入${f.label}`" clearable />
          <el-input-number v-else-if="f.type === 'number'" v-model="form[f.prop]" :min="f.min ?? 0" :max="f.max" style="width: 100%" />
          <el-select v-else-if="f.type === 'select'" v-model="form[f.prop]" :placeholder="f.placeholder || `请选择${f.label}`" clearable style="width: 100%">
            <el-option v-for="o in resolveOptions(f)" :key="o.value" :label="o.label" :value="o.value" />
          </el-select>
          <SlotsSelect v-else-if="f.type === 'slots'" v-model="form[f.prop]" />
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
import SlotsSelect from './SlotsSelect.vue'

const props = defineProps({
  title: { type: String, default: '数据' },
  api: { type: Object, required: true },
  columns: { type: Array, default: () => [] },
  fields: { type: Array, default: () => [] },
  searchKey: { type: String, default: '' }
})

const loading = ref(false)
const saving = ref(false)
const list = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const formRef = ref()

const query = reactive({ page: 1, size: 10, keyword: '' })
const emptyForm = computed(() => {
  const obj = {}
  props.fields.forEach((f) => {
    obj[f.prop] = f.type === 'number' ? (f.default ?? 0) : f.type === 'slots' ? (f.default ?? []) : (f.default ?? '')
  })
  return obj
})
const form = reactive({ ...emptyForm.value })

const rules = computed(() => {
  const r = {}
  props.fields
    .filter((f) => f.required !== false)
    .forEach((f) => {
      r[f.prop] = [{ required: true, message: `请${f.type === 'select' ? '选择' : '输入'}${f.label}`, trigger: f.type === 'select' ? 'change' : 'blur' }]
    })
  return r
})

function resolveOptions(f) {
  if (typeof f.options === 'function') return f.options()
  return f.options || []
}

async function load() {
  loading.value = true
  try {
    const params = { page: query.page, size: query.size }
    if (props.searchKey && query.keyword) params.keyword = query.keyword
    const data = await props.api.list(params)
    list.value = data.list || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

function openAdd() {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, emptyForm.value)
  dialogVisible.value = true
}

function openEdit(row) {
  Object.keys(form).forEach((k) => delete form[k])
  Object.assign(form, emptyForm.value, row)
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
      await props.api.update(form.id, { ...form })
      ElMessage.success('修改成功')
    } else {
      await props.api.create({ ...form })
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function onRemove(row) {
  await ElMessageBox.confirm(`确认删除「${row.name || row.code || row.id}」？`, '提示', { type: 'warning' })
  await props.api.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(load)
</script>
