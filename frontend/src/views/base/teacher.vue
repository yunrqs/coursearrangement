<template>
  <CrudPage title="教师" :api="teacherApi" :columns="columns" :fields="fields" search-key="教师姓名/工号" />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { teacherApi } from '@/api/base'

const WEEK = '一二三四五六日'
const slotsText = (slots) => {
  if (!slots || !slots.length) return '-'
  return slots.map((s) => `周${WEEK[s.weekday - 1]}第${s.startPeriod}节`).join('、')
}

const columns = [
  { prop: 'id', label: 'ID', width: 70 },
  { prop: 'code', label: '工号', width: 110 },
  { prop: 'name', label: '姓名', width: 120 },
  { prop: 'title', label: '职称', width: 100 },
  { prop: 'dailyLimit', label: '日课时上限', width: 110 },
  { prop: 'weeklyLimit', label: '周课时上限', width: 110 },
  { prop: 'forbiddenSlots', label: '禁排时间', formatter: (row) => slotsText(row.forbiddenSlots) }
]
const fields = [
  { prop: 'code', label: '工号', type: 'input' },
  { prop: 'name', label: '姓名', type: 'input' },
  { prop: 'title', label: '职称', type: 'select', options: ['高级', '中级', '初级'].map((x) => ({ value: x, label: x })) },
  { prop: 'dailyLimit', label: '日课时上限', type: 'number', min: 1, default: 4 },
  { prop: 'weeklyLimit', label: '周课时上限', type: 'number', min: 1, default: 20 },
  { prop: 'forbiddenSlots', label: '禁排时间', type: 'slots', required: false }
]
</script>
