<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>{{ isPersonal ? '我的课表（个人）' : '本班课表' }}</span>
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
      <el-alert
        v-if="isPersonal"
        type="success"
        :closable="false"
        show-icon
        :title="`已按个人课表展示：${scheduleName}`"
        style="margin-bottom: 12px"
      />
      <ScheduleGrid :items="items" />
      <el-empty v-if="!items.length" description="暂无排课数据" />
    </el-card>

    <el-dialog v-model="enrollVisible" title="选择我的课" width="720px">
      <el-alert
        type="info"
        :closable="false"
        show-icon
        title="本班课表是全班选课后的并集，请勾选你实际修读的课程，之后课表只显示你选的课。"
        style="margin-bottom: 12px"
      />
      <el-alert
        v-if="isPersonal"
        type="warning"
        :closable="false"
        show-icon
        title="你已导入个人课表；勾选并保存后，课表将改为按你自己的选课展示。"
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
const source = ref('class')
const scheduleName = ref('')
const isPersonal = computed(() => source.value === 'personal')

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
  // 未指定学期时，后端返回默认（个人课表/本班）数据，下拉保持「全部学期」
  source.value = data.source || 'class'
  scheduleName.value = data.scheduleName || ''
  // 学生还没选过课、也没导入个人课表时，引导先选课
  if (
    isStudent.value &&
    !data.enrolledCount &&
    source.value !== 'personal' &&
    !enrollPrompted
  ) {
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
    ElMessage.success(
      res.personalCleared
        ? '已保存选课，原导入的个人课表已被你的选课覆盖'
        : `已保存 ${selectedIds.value.length} 门课`
    )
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
    const lines = [
      `学生：<b>${data.student}</b>　学号：${data.studentNo || '-'}　学期：<b>${data.term || '未识别'}</b>`,
      `解析课程条目：<b>${data.totalEntries}</b> 条，写入课表：<b>${data.itemsCreated}</b> 条`,
      `新增配课 ${data.coursesCreated}、教师 ${data.teachersCreated}、教室 ${data.classroomsCreated}`,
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
