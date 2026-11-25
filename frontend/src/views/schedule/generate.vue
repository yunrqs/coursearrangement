<template>
  <div class="page-container">
    <el-row :gutter="16">
      <el-col :span="8">
        <el-card>
          <template #header>发起自动排课</template>
          <el-form label-width="90px">
            <el-form-item label="方案名称">
              <el-input v-model="form.name" placeholder="如 2025-2026-1 秋季课表" />
            </el-form-item>
            <el-form-item label="学期">
              <el-input v-model="form.semester" placeholder="如 2025-2026-1" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="running" @click="generate">一键排课</el-button>
            </el-form-item>
          </el-form>
          <el-divider content-position="left">算法说明</el-divider>
          <p class="desc">系统读取课程计划、教室、时间片、班级人数与各类约束，运行模拟退火算法生成无冲突课表，并输出结果摘要与执行记录。</p>
        </el-card>
      </el-col>

      <el-col :span="16">
        <el-card>
          <template #header>排课结果摘要</template>
          <el-empty v-if="!summary" description="尚未执行排课" />
          <template v-else>
            <el-row :gutter="16">
              <el-col :span="6"><stat label="任务总数" :value="summary.total" color="#409eff" /></el-col>
              <el-col :span="6"><stat label="排课成功" :value="summary.success" color="#67c23a" /></el-col>
              <el-col :span="6"><stat label="冲突数" :value="summary.conflict" color="#f56c6c" /></el-col>
              <el-col :span="6"><stat label="未排数" :value="summary.unassigned" color="#e6a23c" /></el-col>
            </el-row>
            <el-row :gutter="16" style="margin-top: 16px">
              <el-col :span="6"><stat label="成功率" :value="`${(summary.successRate * 100).toFixed(1)}%`" color="#67c23a" /></el-col>
              <el-col :span="6"><stat label="算法代价" :value="summary.cost" color="#909399" /></el-col>
              <el-col :span="6"><stat label="耗时(秒)" :value="summary.duration" color="#909399" /></el-col>
            </el-row>
            <div v-if="summary.unassignedReasons?.length" class="reasons">
              <div class="reasons-title">未排原因</div>
              <el-tag v-for="r in summary.unassignedReasons" :key="r.reason" type="danger" style="margin: 0 6px 6px 0">
                {{ r.reason }} × {{ r.count }}
              </el-tag>
            </div>
            <div style="margin-top: 16px">
              <el-button type="primary" @click="$router.push('/schedule/timetable')">查看课表</el-button>
              <el-button @click="$router.push('/schedule/runs')">查看执行记录</el-button>
            </div>
          </template>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { defineComponent, h } from 'vue'
import { scheduleApi } from '@/api/schedule'

const running = ref(false)
const summary = ref(null)
const form = reactive({ name: '2025-2026-1 秋季课表', semester: '2025-2026-1' })

const stat = defineComponent({
  props: { label: String, value: [String, Number], color: String },
  setup(props) {
    return () =>
      h('div', { class: 'stat-box' }, [
        h('div', { class: 'stat-value', style: { color: props.color } }, String(props.value)),
        h('div', { class: 'stat-label' }, props.label)
      ])
  }
})

async function generate() {
  if (!form.name) return ElMessage.warning('请输入方案名称')
  running.value = true
  try {
    const data = await scheduleApi.generate({ name: form.name, semester: form.semester })
    summary.value = data.summary
    ElMessage.success('排课完成')
  } finally {
    running.value = false
  }
}
</script>

<style scoped>
.desc {
  color: #909399;
  font-size: 13px;
  line-height: 1.8;
}

.stat-box {
  text-align: center;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.stat-value {
  font-size: 26px;
  font-weight: 700;
}

.stat-label {
  color: #909399;
  font-size: 13px;
  margin-top: 4px;
}

.reasons {
  margin-top: 16px;
}

.reasons-title {
  font-weight: 600;
  margin-bottom: 8px;
}
</style>
