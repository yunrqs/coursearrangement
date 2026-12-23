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
        <el-button v-if="canWrite" type="primary" :icon="Plus" @click="openAdd">新增</el-button>
      </div>

      <el-table v-loading="loading" :data="list" border stripe>
        <el-table-column type="index" label="#" width="60" />
        <el-table-column v-for="col in columns" :key="col.prop" :prop="col.prop" :label="col.label" :width="col.width" :formatter="col.formatter" show-overflow-tooltip />
        <el-table-column v-if="canWrite" label="操作" :width="actionWidth" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="onRemove(row)">删除</el-button>
            <slot name="row-actions" :row="row" />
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
import { toList } from '@/api/helper'
import { useUserStore } from '@/store/user'

const props = defineProps({
  title: { type: String, default: '数据' },
  api: { type: Object, required: true },
  columns: { type: Array, default: () => [] },
  fields: { type: Array, default: () => [] },
  searchKey: { type: String, default: '' },
  // 功能点编码：无权限时隐藏新增/编辑/删除
  perm: { type: String, default: '' },
  // 行数据 → 表单数据（用于类型/字段转换，如禁排时间 JSON 字符串 ↔ 数组）
  rowToForm: { type: Function, default: null },
  // 表单数据 → 提交给接口的载荷
  formToPayload: { type: Function, default: null },
  // 操作列宽度（页面追加自定义按钮时可加宽）
  actionWidth: { type: Number, default: 160 }
})

const userStore = useUserStore()
const canWrite = computed(() => userStore.can(props.perm))

const loading = ref(false)
const saving = ref(false)
const list = ref([])
const total = ref(0)
const allRows = ref([])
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

// 后端列表接口返回全量数组，这里做前端筛选与分页
function applyPage() {
  const kw = (query.keyword || '').trim()
  const rows = kw
    ? allRows.value.filter((x) => `${x.name || ''}${x.code || ''}${x.username || ''}${x.realName || ''}`.includes(kw))
    : allRows.value
  total.value = rows.length
  const start = (query.page - 1) * query.size
  list.value = rows.slice(start, start + query.size)
}

async function load() {
  loading.value = true
  try {
    allRows.value = toList(await props.api.list())
    applyPage()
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
  Object.assign(form, emptyForm.value, props.rowToForm ? props.rowToForm(row) : row)
  dialogVisible.value = true
}

function resetForm() {
  formRef.value?.clearValidate()
}

async function submit() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = {}
    props.fields.forEach((f) => {
      payload[f.prop] = form[f.prop]
    })
    const body = props.formToPayload ? props.formToPayload({ ...payload, id: form.id }) : payload
    if (form.id) {
      await props.api.update(form.id, body)
      ElMessage.success('修改成功')
    } else {
      await props.api.create(body)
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
  try {
    await props.api.remove(row.id)
  } catch (e) {
    // 存在配课/课表/学生等关联时，后端返回 400 说明数量，二次确认后级联删除
    if (!/关联|占用/.test(e.message || '')) return
    await ElMessageBox.confirm(`${e.message}。是否连同关联的配课与课表记录一起删除？`, '存在关联数据', {
      type: 'warning',
      confirmButtonText: '一起删除',
      cancelButtonText: '取消'
    })
    await props.api.remove(row.id, { cascade: true })
  }
  ElMessage.success('删除成功')
  load()
}

onMounted(load)

defineExpose({ load })
</script>
