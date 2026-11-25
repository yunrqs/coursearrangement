<template>
  <CrudPage title="权限" :api="permissionApi" :columns="columns" :fields="fields" search-key="权限名称/标识" />
</template>

<script setup>
import CrudPage from '@/components/CrudPage.vue'
import { permissionApi } from '@/api/system'

const columns = [
  { prop: 'id', label: 'ID', width: 80 },
  { prop: 'code', label: '权限标识', width: 200 },
  { prop: 'name', label: '权限名称', width: 160 },
  { prop: 'menuId', label: '关联菜单ID', width: 120 }
]
const fields = [
  { prop: 'code', label: '权限标识', type: 'input' },
  { prop: 'name', label: '权限名称', type: 'input' },
  { prop: 'menuId', label: '关联菜单ID', type: 'number', min: 1 }
]
</script>
