<template>
  <CrudPage
    title="教师"
    :api="teacherApi"
    :columns="columns"
    :fields="fields"
    search-key="教师姓名/工号"
    perm="base:teacher:manage"
    :row-to-form="rowToForm"
    :form-to-payload="formToPayload"
  />
</template>

<script setup>
import { ref, onMounted } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import { teacherApi } from '@/api/base'
import { timeslotApi } from '@/api/timeslot'
import { toList } from '@/api/helper'

const timeslots = ref([])
const slotMap = () => new Map(timeslots.value.map((t) => [t.id, `周${'一二三四五六日'[(t.weekday || 1) - 1]}第${t.startPeriod}节`]))
const slotsText = (ids) => {
  if (!ids) return '-'
  const map = slotMap()
  const arr = Array.isArray(ids) ? ids : []
  return arr.length ? arr.map((id) => map.get(id) || `#${id}`).join('、') : '-'
}

// 后端 forbidden_time_slots 为 JSON 数组字符串，表单里用 id 数组
const parseSlots = (raw) => {
  if (Array.isArray(raw)) return raw
  try {
    const v = JSON.parse(raw || '[]')
    return Array.isArray(v) ? v : []
  } catch (e) {
    return []
  }
}

const rowToForm = (row) => ({ ...row, forbiddenTimeSlots: parseSlots(row.forbiddenTimeSlots) })
const formToPayload = ({ id, forbiddenTimeSlots, ...rest }) => ({
  ...rest,
  forbiddenTimeSlots: JSON.stringify(forbiddenTimeSlots || [])
})

const columns = [
  { prop: 'id', label: 'ID', width: 70 },
  { prop: 'code', label: '工号', width: 110 },
  { prop: 'name', label: '姓名', width: 120 },
  { prop: 'title', label: '职称', width: 100 },
  { prop: 'forbiddenTimeSlots', label: '禁排时间', formatter: (row) => slotsText(row.forbiddenTimeSlots) }
]
const fields = [
  { prop: 'code', label: '工号', type: 'input' },
  { prop: 'name', label: '姓名', type: 'input' },
  { prop: 'title', label: '职称', type: 'select', options: ['教授', '副教授', '讲师', '助教'].map((x) => ({ value: x, label: x })) },
  { prop: 'forbiddenTimeSlots', label: '禁排时间', type: 'slots', required: false }
]

onMounted(async () => {
  timeslots.value = toList(await timeslotApi.list())
})
</script>
