<template>
  <CrudPage title="校区" :api="campusApi" :columns="columns" :fields="fields" search-key="校区名称" />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { campusApi } from '@/api/org'

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'name', label: '校区名称' }
]
const fields = [{ prop: 'name', label: '校区名称', type: 'input' }]
</script>
