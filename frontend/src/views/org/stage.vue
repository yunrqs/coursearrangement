<template>
  <CrudPage title="学段" :api="stageApi" :columns="columns" :fields="fields" search-key="学段名称" />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { stageApi } from '@/api/org'

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'name', label: '学段名称' }
]
const fields = [{ prop: 'name', label: '学段名称', type: 'input' }]
</script>
