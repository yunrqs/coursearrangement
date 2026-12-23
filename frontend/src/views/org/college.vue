<template>
  <CrudPage
    title="学院"
    :api="collegeApi"
    :columns="columns"
    :fields="fields"
    search-key="学院名称/编号"
    perm="org:manage"
  />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { collegeApi } from '@/api/org'

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'code', label: '学院编号', width: 140 },
  { prop: 'name', label: '学院名称', width: 180 }
]
const fields = [
  { prop: 'code', label: '学院编号', type: 'input' },
  { prop: 'name', label: '学院名称', type: 'input' }
]
</script>
