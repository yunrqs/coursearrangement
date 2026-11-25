<template>
  <CrudPage title="课程" :api="courseApi" :columns="columns" :fields="fields" search-key="课程名称" />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { courseApi } from '@/api/base'

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'code', label: '课程编号', width: 120 },
  { prop: 'name', label: '课程名称' },
  { prop: 'type', label: '所需教室类型', width: 130 },
  { prop: 'weeklyHours', label: '周学时', width: 100 }
]
const fields = [
  { prop: 'code', label: '课程编号', type: 'input' },
  { prop: 'name', label: '课程名称', type: 'input' },
  { prop: 'type', label: '所需教室类型', type: 'select', options: ['普通', '机房', '实验室', '体育馆'].map((x) => ({ value: x, label: x })) },
  { prop: 'weeklyHours', label: '周学时', type: 'number', min: 1, default: 2 }
]
</script>
