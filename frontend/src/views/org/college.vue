<template>
  <CrudPage title="学院" :api="collegeApi" :columns="columns" :fields="fields" search-key="学院名称" />
</template>

<script setup>
import { ref, onMounted } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import { collegeApi, campusApi } from '@/api/org'

const campuses = ref([])
const campusName = (id) => campuses.value.find((c) => c.id === id)?.name || '-'
const campusOptions = () => campuses.value.map((c) => ({ value: c.id, label: c.name }))

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'name', label: '学院名称' },
  { prop: 'campusId', label: '所属校区', formatter: (row) => campusName(row.campusId) }
]
const fields = [
  { prop: 'name', label: '学院名称', type: 'input' },
  { prop: 'campusId', label: '所属校区', type: 'select', options: campusOptions }
]

onMounted(async () => {
  campuses.value = await campusApi.list({ all: 1 })
})
</script>
