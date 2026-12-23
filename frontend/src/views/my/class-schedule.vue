<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>本班课表</span>
          <div class="header-actions">
            <el-select
              v-model="term"
              placeholder="全部学期"
              clearable
              style="width: 170px"
              @change="load"
            >
              <el-option label="全部学期" value="" />
              <el-option v-for="t in terms" :key="t" :label="t" :value="t" />
            </el-select>
            <el-button v-if="isStudent" :icon="Select" @click="openEnroll">选择我的课</el-button>
            <el-upload
              v-if="isStudent"
              action="#"
              :show-file-list="false"
              :before-upload="handleImport"
              accept=".pdf"
            >
              <el-button type="primary" :icon="Upload">导入个人课表(PDF)</el-button>
            </el-upload>
          </div>
        </div>
      </template>
      <ScheduleGrid :items="items" />
      <el-empty v-if="!items.length" description="暂无排课数据" />
    </el-card>

    <el-dialog v-model="enrollVisible" title="选择我的课" width="720px">
      <el-alert
        type="info"
        :closable="false"
        show-icon
        title="本班课表是全班选课后的并集，请勾选你实际修读的课程；排课时会按你的选课为你分配课程，课表也只显示你选的课。"
        style="margin-bottom: 12px"
      />
      <el-empty v-if="!enrollOptions.length" description="本班暂无可选课程" />
      <el-tabs v-else v-model="enrollTerm">
        <el-tab-pane v-for="t in enrollTerms" :key="t" :label="t" :name="t">
          <el-checkbox-group v-model="selectedIds" class="enroll-list">
            <el-checkbox
              v-for="c in optionsOfTerm(t)"
              :key="c.courseId"
              :value="c.courseId"
              class="enroll-item"
            >
              {{ c.name }} · {{ c.teacherName }} · 周{{ c.weeklyHours }}节
            </el-checkbox>
          </el-checkbox-group>
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button @click="enrollVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingEnroll" @click="saveEnroll">
          保存（已选 {{ selectedIds.length }} 门）
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Upload, Select } from '@element-plus/icons-vue'
import ScheduleGrid from '@/components/ScheduleGrid.vue'
import { scheduleApi } from '@/api/schedule'
import { useUserStore } from '@/store/user'

const userStore = useUserStore()
const isStudent = computed(() => userStore.roleCodes.includes('student'))
const items = ref([])
const terms = ref([])
const term = ref('')

// 选课弹窗
const enrollVisible = ref(false)
const enrollOptions = ref([])
const selectedIds = ref([])
const enrollTerm = ref('')
const savingEnroll = ref(false)
let enrollPrompted = false

const enrollTerms = computed(() => [
  ...new Set(enrollOptions.value.map((o) => o.term || '未设置学期'))
])
const optionsOfTerm = (t) =>
  enrollOptions.value.filter((o) => (o.term || '未设置学期') === t)

async function load() {
  const data = await scheduleApi.myClass({ term: term.value || undefined })
  items.value = data.list || []
  terms.value = data.terms || []
  // 学生还没勾选课程时，引导先选课
  if (isStudent.value && !data.enrolledCount && !enrollPrompted) {
    enrollPrompted = true
    await openEnroll()
  }
}

async function openEnroll() {
  const data = await scheduleApi.courseOptions()
  enrollOptions.value = data.list || []
  selectedIds.value = enrollOptions.value.filter((o) => o.selected).map((o) => o.courseId)
  enrollTerm.value = enrollTerms.value[0] || ''
  enrollVisible.value = true
}

async function saveEnroll() {
  savingEnroll.value = true
  try {
    const res = await scheduleApi.saveEnrollments(selectedIds.value)
    ElMessage.success(`已保存 ${res.count ?? selectedIds.value.length} 门课，排课时将按你的选课分配课程`)
    enrollVisible.value = false
    await load()
  } finally {
    savingEnroll.value = false
  }
}

async function handleImport(file) {
  const fd = new FormData()
  fd.append('file', file)
  try {
    const data = await scheduleApi.importMyTimetable(fd)
    const unmatched = (data.unmatched || []).map((u) => (u.teacher ? `${u.course}（${u.teacher}）` : u.course))
    const lines = [
      `学生：<b>${data.student}</b>　学号：${data.studentNo || '-'}　学期：<b>${data.term || '未识别'}</b>`,
      `解析课程条目：<b>${data.totalEntries}</b> 条，匹配本班课程：<b>${data.matchedCourses}</b> 门`,
      `已同步到「选择我的课」，排课时将按匹配结果为你分配课程`,
      unmatched.length ? `未匹配到本班课程的条目：${unmatched.join('、')}` : '全部条目均已匹配',
      data.skipped?.length ? `跳过 ${data.skipped.length} 条（格式无法识别）` : '无跳过条目'
    ]
    ElMessageBox.alert(lines.join('<br/>'), '个人课表导入完成', {
      dangerouslyUseHTMLString: true,
      confirmButtonText: '知道了'
    })
    await load()
  } catch (e) {
    // 错误提示由请求拦截器统一处理
  }
  return false
}

onMounted(load)
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.enroll-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.enroll-item {
  height: auto;
  margin-right: 0;
}
</style>
