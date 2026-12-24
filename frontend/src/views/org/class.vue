<template>
  <div>
    <CrudPage
      ref="tableRef"
      title="班级"
      :api="classApi"
      :columns="columns"
      :fields="fields"
      search-key="班级名称/编号"
      perm="base:class:manage"
      :action-width="220"
    >
      <template #row-actions="{ row }">
        <el-button link type="primary" @click="openRoster(row)">学生</el-button>
      </template>
    </CrudPage>

    <el-dialog v-model="rosterVisible" :title="`班级学生 - ${currentClass?.name || ''}`" width="640px">
      <el-select
        v-model="selected"
        multiple
        filterable
        placeholder="选择学生（可按姓名/用户名搜索）"
        style="width: 100%"
      >
        <el-option
          v-for="s in allStudents"
          :key="s.id"
          :label="`${s.realName}（${s.username}）`"
          :value="s.id"
        />
      </el-select>
      <div class="tip">未选中的原班级学生将被移出该班；班级人数按实际学生自动统计。</div>
      <template #footer>
        <el-button @click="rosterVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingRoster" @click="saveRoster">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import { classApi, collegeApi, gradeApi } from '@/api/org'
import { userApi } from '@/api/system'
import { toList } from '@/api/helper'

const colleges = ref([])
const tableRef = ref()
const grades = ref([])
const mapName = (list, id) => list.value.find((x) => x.id === id)?.name || '-'

const columns = [
  { prop: 'id', label: 'ID', width: 70 },
  { prop: 'name', label: '班级名称', width: 160 },
  { prop: 'code', label: '编号', width: 110 },
  { prop: 'studentCount', label: '人数', width: 80 },
  { prop: 'collegeId', label: '学院', formatter: (row) => mapName(colleges, row.collegeId) },
  { prop: 'gradeId', label: '年级', formatter: (row) => mapName(grades, row.gradeId) }
]
const fields = [
  { prop: 'name', label: '班级名称', type: 'input' },
  { prop: 'code', label: '班级编号', type: 'input' },
  { prop: 'collegeId', label: '所属学院', type: 'select', required: false, options: () => colleges.value.map((x) => ({ value: x.id, label: x.name })) },
  { prop: 'gradeId', label: '所属年级', type: 'select', required: false, options: () => grades.value.map((x) => ({ value: x.id, label: x.name })) }
]

// ---- 班级学生名单 ----
const rosterVisible = ref(false)
const savingRoster = ref(false)
const currentClass = ref(null)
const allStudents = ref([])
const selected = ref([])

async function openRoster(row) {
  currentClass.value = row
  selected.value = []
  rosterVisible.value = true
  const [all, mine] = await Promise.all([userApi.list(), classApi.students(row.id)])
  allStudents.value = toList(all).filter((u) => u.role === 'student')
  selected.value = toList(mine).map((u) => u.id)
}

async function saveRoster() {
  savingRoster.value = true
  try {
    await classApi.assignStudents(currentClass.value.id, selected.value)
    ElMessage.success('班级学生已更新')
    rosterVisible.value = false
    tableRef.value?.load()
  } finally {
    savingRoster.value = false
  }
}

onMounted(async () => {
  const [co, g] = await Promise.all([
    collegeApi.list(),
    gradeApi.list()
  ])
  colleges.value = toList(co)
  grades.value = toList(g)
})
</script>

<style scoped>
.tip {
  margin-top: 10px;
  font-size: 12px;
  color: #909399;
}
</style>
