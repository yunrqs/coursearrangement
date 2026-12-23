<template>
  <div class="page-container">
    <el-row :gutter="16">
      <el-col :span="6"><el-card shadow="hover"><div class="stat"><div class="v" style="color:#409eff">{{ overview.total ?? '-' }}</div><div class="l">任务总数</div></div></el-card></el-col>
      <el-col :span="6"><el-card shadow="hover"><div class="stat"><div class="v" style="color:#67c23a">{{ overview.success ?? '-' }}</div><div class="l">排课成功</div></div></el-card></el-col>
      <el-col :span="6"><el-card shadow="hover"><div class="stat"><div class="v" style="color:#f56c6c">{{ overview.conflict ?? '-' }}</div><div class="l">冲突数</div></div></el-card></el-col>
      <el-col :span="6"><el-card shadow="hover"><div class="stat"><div class="v" style="color:#e6a23c">{{ rate }}</div><div class="l">成功率</div></div></el-card></el-col>
    </el-row>

    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="14">
        <el-card>
          <template #header>
            <div class="chart-header">
              <span>课时分布</span>
              <el-radio-group v-model="distDimension" size="small" @change="loadDistribution">
                <el-radio-button value="teacher">教师</el-radio-button>
                <el-radio-button value="class">班级</el-radio-button>
                <el-radio-button value="college">学院</el-radio-button>
                <el-radio-button value="classroom">教室</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="distRef" style="height: 320px" />
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card>
          <template #header>教室利用率</template>
          <div ref="utilRef" style="height: 320px" />
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top: 16px">
      <template #header>空教室查询</template>
      <div class="search-bar">
        <el-form :inline="true">
          <el-form-item label="星期">
            <el-select v-model="emptyQuery.weekday" style="width: 120px">
              <el-option v-for="w in 5" :key="w" :label="`周${WEEK[w - 1]}`" :value="w" />
            </el-select>
          </el-form-item>
          <el-form-item label="节次">
            <el-select v-model="emptyQuery.startPeriod" style="width: 120px">
              <el-option v-for="p in 12" :key="p" :label="`第${p}节`" :value="p" />
            </el-select>
          </el-form-item>
          <el-form-item label="周次">
            <el-select v-model="emptyQuery.week" style="width: 130px">
              <el-option label="全部周次" :value="0" />
              <el-option v-for="w in 20" :key="w" :label="`第${w}周`" :value="w" />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="queryEmpty">查询</el-button>
          </el-form-item>
        </el-form>
      </div>
      <el-table v-loading="emptyLoading" :data="emptyRooms" border stripe>
        <el-table-column prop="name" label="教室" width="140" />
        <el-table-column prop="code" label="编号" width="120" />
        <el-table-column prop="roomType" label="类型" width="120" />
        <el-table-column prop="capacity" label="容量" width="100" />
        <el-table-column prop="building" label="教学楼" />
      </el-table>
      <el-empty v-if="!emptyLoading && !emptyRooms.length" description="该时段无空教室" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import * as echarts from 'echarts'
import { statsApi } from '@/api/stats'

const WEEK = ['一', '二', '三', '四', '五', '六', '日']
const overview = ref({})
const distDimension = ref('teacher')
const distRef = ref()
const utilRef = ref()
const emptyRooms = ref([])
const emptyLoading = ref(false)
const emptyQuery = ref({ weekday: 1, startPeriod: 1, week: 0 })

const rate = computed(() => (overview.value.successRate != null ? `${(overview.value.successRate * 100).toFixed(1)}%` : '-'))

function renderBar(el, data, color, isPercent) {
  if (!el) return
  const chart = echarts.init(el)
  chart.setOption({
    grid: { left: 50, right: 16, top: 20, bottom: 40 },
    tooltip: { trigger: 'axis', valueFormatter: (v) => (isPercent ? `${(v * 100).toFixed(1)}%` : `${v} 课时`) },
    xAxis: { type: 'category', data: data.map((d) => d.name), axisLabel: { rotate: 30 } },
    yAxis: { type: 'value', axisLabel: { formatter: (v) => (isPercent ? `${(v * 100).toFixed(0)}%` : v) } },
    series: [{ type: 'bar', data: data.map((d) => (isPercent ? d.rate : d.hours)), itemStyle: { color }, barMaxWidth: 36 }]
  })
  window.addEventListener('resize', () => chart.resize())
}

async function loadDistribution() {
  const data = await statsApi.hourDistribution({ dimension: distDimension.value })
  renderBar(distRef.value, data, '#409eff', false)
}

async function loadUtilization() {
  const data = await statsApi.classroomUtilization()
  renderBar(utilRef.value, data, '#67c23a', true)
}

async function queryEmpty() {
  emptyLoading.value = true
  try {
    emptyRooms.value = await statsApi.emptyClassrooms({
      weekday: emptyQuery.value.weekday,
      startPeriod: emptyQuery.value.startPeriod,
      week: emptyQuery.value.week || undefined
    })
  } finally {
    emptyLoading.value = false
  }
}

onMounted(async () => {
  overview.value = await statsApi.overview()
  loadDistribution()
  loadUtilization()
  queryEmpty()
})
</script>

<style scoped>
.stat {
  text-align: center;
}

.stat .v {
  font-size: 28px;
  font-weight: 700;
}

.stat .l {
  color: #909399;
  font-size: 13px;
  margin-top: 4px;
}

.chart-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
</style>
