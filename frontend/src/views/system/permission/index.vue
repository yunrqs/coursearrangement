<template>
  <CrudPage
    title="功能点"
    :api="permissionApi"
    :columns="columns"
    :fields="fields"
    search-key="权限名称/标识"
    perm="system:rbac:manage"
  />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { permissionApi } from '@/api/system'

const columns = [
  { prop: 'id', label: 'ID', width: 70 },
  { prop: 'code', label: '功能点编码', width: 220 },
  { prop: 'name', label: '名称', width: 180 },
  { prop: 'type', label: '类型', width: 100 },
  { prop: 'resourcePath', label: '资源路径', width: 220 },
  { prop: 'httpMethod', label: '方法', width: 100 }
]
const fields = [
  { prop: 'code', label: '功能点编码', type: 'input' },
  { prop: 'name', label: '名称', type: 'input' },
  { prop: 'type', label: '类型', type: 'select', options: ['api', 'button', 'data'].map((x) => ({ value: x, label: x })), default: 'api' },
  { prop: 'resourcePath', label: '资源路径', type: 'input', required: false },
  { prop: 'httpMethod', label: 'HTTP 方法', type: 'select', required: false, options: ['GET', 'POST', 'PUT', 'DELETE', '*'].map((x) => ({ value: x, label: x })) }
]
</script>
