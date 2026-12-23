<template>
  <CrudPage
    title="教室"
    :api="classroomApi"
    :columns="columns"
    :fields="fields"
    search-key="教室名称/编号"
    perm="base:classroom:manage"
  />
</template>

<script setup>
import { ref, onMounted } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import { classroomApi } from '@/api/base'
import { collegeApi } from '@/api/org'
import { toList } from '@/api/helper'

const colleges = ref([])
const mapName = (list, id) => list.value.find((x) => x.id === id)?.name || '-'

const columns = [
  { prop: 'id', label: 'ID', width: 70 },
  { prop: 'name', label: '教室名称', width: 140 },
  { prop: 'code', label: '编号', width: 110 },
  { prop: 'capacity', label: '容量', width: 80 },
  { prop: 'roomType', label: '类型', width: 110 },
  { prop: 'building', label: '教学楼', width: 120 },
  { prop: 'floorNo', label: '楼层', width: 80 },
  { prop: 'collegeId', label: '学院', formatter: (row) => mapName(colleges, row.collegeId) }
]
const fields = [
  { prop: 'name', label: '教室名称', type: 'input' },
  { prop: 'code', label: '教室编号', type: 'input' },
  { prop: 'capacity', label: '容量', type: 'number', min: 0, default: 50 },
  { prop: 'roomType', label: '类型', type: 'select', options: ['普通', '机房', '实验室', '体育馆'].map((x) => ({ value: x, label: x })) },
  { prop: 'building', label: '教学楼', type: 'input', required: false },
  { prop: 'floorNo', label: '楼层', type: 'input', required: false },
  { prop: 'collegeId', label: '所属学院', type: 'select', required: false, options: () => colleges.value.map((x) => ({ value: x.id, label: x.name })) }
]

onMounted(async () => {
  colleges.value = toList(await collegeApi.list())
})
</script>
