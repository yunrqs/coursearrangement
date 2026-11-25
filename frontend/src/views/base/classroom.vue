<template>
  <CrudPage title="教室" :api="classroomApi" :columns="columns" :fields="fields" search-key="教室名称" />
</template>

<script setup>
import { ref, onMounted } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import { classroomApi, buildingApi } from '@/api/base'
import { campusApi, collegeApi } from '@/api/org'

const campuses = ref([])
const colleges = ref([])
const buildings = ref([])
const mapName = (list, id) => list.value.find((x) => x.id === id)?.name || '-'

const columns = [
  { prop: 'id', label: 'ID', width: 70 },
  { prop: 'name', label: '教室名称', width: 120 },
  { prop: 'code', label: '编号', width: 110 },
  { prop: 'capacity', label: '容量', width: 80 },
  { prop: 'type', label: '类型', width: 110 },
  { prop: 'campusId', label: '校区', formatter: (row) => mapName(campuses, row.campusId) },
  { prop: 'collegeId', label: '学院', formatter: (row) => mapName(colleges, row.collegeId) },
  { prop: 'buildingId', label: '教学楼', formatter: (row) => mapName(buildings, row.buildingId) }
]
const fields = [
  { prop: 'name', label: '教室名称', type: 'input' },
  { prop: 'code', label: '教室编号', type: 'input' },
  { prop: 'capacity', label: '容量', type: 'number', min: 0, default: 50 },
  { prop: 'type', label: '类型', type: 'select', options: ['普通', '机房', '实验室', '体育馆'].map((x) => ({ value: x, label: x })) },
  { prop: 'campusId', label: '所属校区', type: 'select', options: () => campuses.value.map((x) => ({ value: x.id, label: x.name })) },
  { prop: 'collegeId', label: '所属学院', type: 'select', options: () => colleges.value.map((x) => ({ value: x.id, label: x.name })) },
  { prop: 'buildingId', label: '教学楼', type: 'select', options: () => buildings.value.map((x) => ({ value: x.id, label: x.name })) }
]

onMounted(async () => {
  const [c, co, b] = await Promise.all([
    campusApi.list({ all: 1 }),
    collegeApi.list({ all: 1 }),
    buildingApi.list({ all: 1 })
  ])
  campuses.value = c
  colleges.value = co
  buildings.value = b
})
</script>
