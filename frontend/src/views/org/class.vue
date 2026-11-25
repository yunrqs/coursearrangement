<template>
  <CrudPage title="班级" :api="classApi" :columns="columns" :fields="fields" search-key="班级名称/编号" />
</template>

<script setup>
import { ref, onMounted } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import { classApi, campusApi, collegeApi, gradeApi } from '@/api/org'

const campuses = ref([])
const colleges = ref([])
const grades = ref([])
const mapName = (list, id) => list.value.find((x) => x.id === id)?.name || '-'
const WEEK = '一二三四五六日'
const slotsText = (slots) => {
  if (!slots || !slots.length) return '-'
  return slots.map((s) => `周${WEEK[s.weekday - 1]}第${s.startPeriod}节`).join('、')
}

const columns = [
  { prop: 'id', label: 'ID', width: 70 },
  { prop: 'name', label: '班级名称', width: 140 },
  { prop: 'code', label: '编号', width: 110 },
  { prop: 'headcount', label: '人数', width: 80 },
  { prop: 'campusId', label: '校区', formatter: (row) => mapName(campuses, row.campusId) },
  { prop: 'collegeId', label: '学院', formatter: (row) => mapName(colleges, row.collegeId) },
  { prop: 'gradeId', label: '年级', formatter: (row) => mapName(grades, row.gradeId) },
  { prop: 'forbiddenSlots', label: '禁排时间', formatter: (row) => slotsText(row.forbiddenSlots) }
]
const fields = [
  { prop: 'name', label: '班级名称', type: 'input' },
  { prop: 'code', label: '班级编号', type: 'input' },
  { prop: 'headcount', label: '人数', type: 'number', min: 1, default: 45 },
  { prop: 'campusId', label: '所属校区', type: 'select', options: () => campuses.value.map((x) => ({ value: x.id, label: x.name })) },
  { prop: 'collegeId', label: '所属学院', type: 'select', options: () => colleges.value.map((x) => ({ value: x.id, label: x.name })) },
  { prop: 'gradeId', label: '所属年级', type: 'select', options: () => grades.value.map((x) => ({ value: x.id, label: x.name })) },
  { prop: 'forbiddenSlots', label: '禁排时间', type: 'slots', required: false }
]

onMounted(async () => {
  const [c, co, g] = await Promise.all([
    campusApi.list({ all: 1 }),
    collegeApi.list({ all: 1 }),
    gradeApi.list({ all: 1 })
  ])
  campuses.value = c
  colleges.value = co
  grades.value = g
})
</script>
