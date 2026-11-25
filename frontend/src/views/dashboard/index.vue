<template>
  <div class="page-container">
    <el-row :gutter="16">
      <el-col v-for="card in cards" :key="card.label" :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" :style="{ background: card.bg }">
              <el-icon :size="26" color="#fff"><component :is="card.icon" /></el-icon>
            </div>
            <div>
              <div class="stat-value">{{ card.value }}</div>
              <div class="stat-label">{{ card.label }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="14">
        <el-card>
          <template #header>教师课时分布</template>
          <div ref="teacherChartRef" style="height: 320px" />
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card>
          <template #header>班级课时分布</template>
          <div ref="classChartRef" style="height: 320px" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import * as echarts from 'echarts'
import { statsApi } from '@/api/stats'

const overview = ref({})
const teacherChartRef = ref()
const classChartRef = ref()

const cards = computed(() => [
  { label: '排课任务总数', value: overview.value.total ?? '-', icon: 'List', bg: '#409eff' },
  { label: '成功排课数', value: overview.value.success ?? '-', icon: 'CircleCheck', bg: '#67c23a' },
  { label: '冲突数', value: overview.value.conflict ?? '-', icon: 'Warning', bg: '#f56c6c' },
  { label: '成功率', value: overview.value.successRate != null ? `${(overview.value.successRate * 100).toFixed(1)}%` : '-', icon: 'TrendCharts', bg: '#e6a23c' }
])

function renderBar(el, data, color) {
  if (!el) return
  const chart = echarts.init(el)
  chart.setOption({
    grid: { left: 40, right: 16, top: 20, bottom: 40 },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: data.map((d) => d.name), axisLabel: { rotate: 30 } },
    yAxis: { type: 'value', name: '课时' },
    series: [{ type: 'bar', data: data.map((d) => d.hours), itemStyle: { color }, barMaxWidth: 36 }]
  })
  window.addEventListener('resize', () => chart.resize())
}

onMounted(async () => {
  overview.value = await statsApi.overview()
  renderBar(teacherChartRef.value, overview.value.teacherLoad || [], '#409eff')
  renderBar(classChartRef.value, overview.value.classLoad || [], '#67c23a')
})
</script>

<style scoped>
.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
}

.stat-icon {
  width: 52px;
  height: 52px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #303133;
}

.stat-label {
  color: #909399;
  font-size: 13px;
}
</style>
