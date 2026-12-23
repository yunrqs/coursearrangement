<template>
  <CrudPage
    title="学段"
    :api="stageApi"
    :columns="columns"
    :fields="fields"
    search-key="学段名称/编号"
    perm="org:manage"
  />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { stageApi } from '@/api/org'

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'code', label: '学段编号', width: 140 },
  { prop: 'name', label: '学段名称', width: 180 },
  { prop: 'level', label: '层级', width: 100 }
]
const fields = [
  { prop: 'code', label: '学段编号', type: 'input' },
  { prop: 'name', label: '学段名称', type: 'input' },
  { prop: 'level', label: '层级', type: 'number', required: false, default: 1 }
]
</script>
