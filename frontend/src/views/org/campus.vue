<template>
  <CrudPage
    title="校区"
    :api="campusApi"
    :columns="columns"
    :fields="fields"
    search-key="校区名称/编号"
    perm="org:manage"
  />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { campusApi } from '@/api/org'

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'code', label: '校区编号', width: 140 },
  { prop: 'name', label: '校区名称', width: 160 },
  { prop: 'address', label: '地址' }
]
const fields = [
  { prop: 'code', label: '校区编号', type: 'input' },
  { prop: 'name', label: '校区名称', type: 'input' },
  { prop: 'address', label: '地址', type: 'input', required: false }
]
</script>
