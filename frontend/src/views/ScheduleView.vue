<template>
  <div>
    <el-card>
      <template #header>
        <div class="header">
          <span>排课与课表</span>
          <el-button type="primary" @click="generate">自动排课</el-button>
        </div>
      </template>
      <el-empty description="课表展示区域（待实现，需与后端 /api/schedule/generate 接口联调）" />
    </el-card>
  </div>
</template>

<script setup>
import { scheduleApi } from '../api'

async function generate() {
  const resp = await scheduleApi.generate({})
  console.log('排课结果', resp)
}
</script>

<style scoped>
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>