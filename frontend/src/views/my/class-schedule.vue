<template>
  <div class="page-container">
    <el-card>
      <template #header>本班课表</template>
      <ScheduleGrid :items="items" />
      <el-empty v-if="!items.length" description="暂无排课数据" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import ScheduleGrid from '@/components/ScheduleGrid.vue'
import { scheduleApi } from '@/api/schedule'

const items = ref([])

onMounted(async () => {
  const data = await scheduleApi.myClass()
  items.value = data.list || []
})
</script>
