<template>
  <CrudPage
    title="年级"
    :api="gradeApi"
    :columns="columns"
    :fields="fields"
    search-key="年级名称/编号"
    perm="org:manage"
  />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { gradeApi } from '@/api/org'

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'code', label: '年级编号', width: 140 },
  { prop: 'name', label: '年级名称', width: 160 },
  { prop: 'entryYear', label: '入学年份', width: 110 }
]
const fields = [
  { prop: 'code', label: '年级编号', type: 'input' },
  { prop: 'name', label: '年级名称', type: 'input' },
  { prop: 'entryYear', label: '入学年份', type: 'number', required: false, default: 2023 }
]
</script>
