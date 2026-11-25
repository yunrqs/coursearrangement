<template>
  <CrudPage title="年级" :api="gradeApi" :columns="columns" :fields="fields" search-key="年级名称" />
</template>

<script setup>
import { ref, onMounted } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import { gradeApi, stageApi } from '@/api/org'

const stages = ref([])
const stageName = (id) => stages.value.find((c) => c.id === id)?.name || '-'
const stageOptions = () => stages.value.map((c) => ({ value: c.id, label: c.name }))

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'name', label: '年级名称' },
  { prop: 'stageId', label: '所属学段', formatter: (row) => stageName(row.stageId) }
]
const fields = [
  { prop: 'name', label: '年级名称', type: 'input' },
  { prop: 'stageId', label: '所属学段', type: 'select', options: stageOptions }
]

onMounted(async () => {
  stages.value = await stageApi.list({ all: 1 })
})
</script>
