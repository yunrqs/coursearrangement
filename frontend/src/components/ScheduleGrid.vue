<template>
  <div class="grid-wrap">
    <div v-if="items.length" class="week-bar">
      <span class="week-label">周次</span>
      <select v-model.number="week" class="week-select">
        <option :value="0">全部周次</option>
        <option v-for="w in maxWeek" :key="w" :value="w">第{{ w }}周</option>
      </select>
      <span class="week-tip">同一门课不同周次可能换教师/教室</span>
    </div>
    <table class="schedule-table">
      <thead>
        <tr>
          <th class="corner period-header section-head">时间段</th>
          <th class="corner period-header period-head">节次</th>
          <th v-for="w in weekdays" :key="w" class="period-header">{{ weekdayLabel(w) }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="p in periods" :key="p">
          <td v-if="isSectionStart(p)" class="section-label" :rowspan="sectionSpan(p)">
            {{ sectionLabel(p) }}
          </td>
          <td class="period-header period-label">{{ `第${p}节` }}</td>
          <template v-for="w in weekdays" :key="`${w}-${p}`">
            <td
              v-if="!isCovered(w, p)"
              class="cell"
              :class="{ occupied: isOccupied(w, p) }"
              :rowspan="cellRowspan(w, p)"
              :style="{ height: cellRowspan(w, p) * ROW_HEIGHT + 'px' }"
            >
              <div
                v-if="cellContent(w, p)"
                class="cell-scroll"
                :style="{ maxHeight: cellRowspan(w, p) * ROW_HEIGHT + 'px' }"
              >
                <div
                  v-for="(it, idx) in cellItems(w, p)"
                  :key="it.id || idx"
                  class="schedule-cell"
                  :class="{ conflict: it.conflict, editable }"
                  @click="editable && emit('cell-click', it)"
                >
                  <div class="course-name">{{ it.courseName }}</div>
                  <div class="course-meta">{{ it.teacherName }}</div>
                  <div class="course-meta">{{ it.classroomName }}</div>
                </div>
              </div>
            </td>
          </template>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { isActiveInWeek, maxWeekOf } from '@/utils/weeks'

const props = defineProps({
  items: { type: Array, default: () => [] },
  weekdays: { type: Array, default: () => [1, 2, 3, 4, 5] },
  // 教务课表标准为 12 节：上午 1-5、下午 6-9、晚上 10-12
  periods: { type: Array, default: () => Array.from({ length: 12 }, (_, i) => i + 1) },
  editable: { type: Boolean, default: false }
})
const emit = defineEmits(['cell-click'])

const week = ref(0)
const ROW_HEIGHT = 68
// 学期最多排到第 17 周
const maxWeek = computed(() => Math.max(maxWeekOf(props.items), 17))
const visibleItems = computed(() =>
  week.value ? props.items.filter((it) => isActiveInWeek(it, week.value)) : props.items
)

const WEEK = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const weekdayLabel = (w) => WEEK[w - 1] || `周${w}`

const SECTIONS = [
  { label: '上午', from: 1, to: 5 },
  { label: '下午', from: 6, to: 9 },
  { label: '晚上', from: 10, to: 12 }
]

const sectionStart = (p) => SECTIONS.find((s) => s.from === p)

function isSectionStart(p) {
  return !!sectionStart(p)
}

function sectionLabel(p) {
  return sectionStart(p)?.label || ''
}

function sectionSpan(p) {
  const s = sectionStart(p)
  if (!s) return 1
  const covered = props.periods.filter((x) => x >= s.from && x <= s.to).length
  return covered || s.to - s.from + 1
}

// 每个 (weekday, periodIndex) 格子上的条目（含 rowspan 占位）
const grid = computed(() => {
  const map = {}
  for (const w of props.weekdays) {
    const col = new Array(props.periods.length).fill(null)
    const items = visibleItems.value
      .filter((it) => it.weekday === w)
      .sort((a, b) => a.startPeriod - b.startPeriod)
    for (const it of items) {
      const startIdx = props.periods.indexOf(it.startPeriod)
      const endIdx = props.periods.indexOf(it.endPeriod)
      if (startIdx < 0) continue
      const span = Math.max(1, (endIdx >= startIdx ? endIdx : startIdx) - startIdx + 1)
      const clamped = Math.min(span, col.length - startIdx)
      const existing = col[startIdx]
      if (existing === null) {
        col[startIdx] = { items: [it], rowspan: clamped }
        for (let i = startIdx + 1; i < startIdx + clamped && i < col.length; i++) col[i] = 'covered'
      } else if (existing === 'covered') {
        // 起始被其它条目覆盖：作为冲突叠加到其起始格
        let s = startIdx
        while (s > 0 && col[s] === 'covered') s--
        if (col[s] && Array.isArray(col[s].items)) col[s].items.push(it)
      } else {
        // 同一格已有多门课：并入该格，若本课时跨节更多则把格子一起撑高
        existing.items.push(it)
        let span = existing.rowspan
        while (
          span < clamped &&
          startIdx + span < col.length &&
          col[startIdx + span] === null
        ) {
          col[startIdx + span] = 'covered'
          span++
        }
        existing.rowspan = span
      }
    }
    map[w] = col
  }
  return map
})

function cellAt(w, p) {
  const col = grid.value[w]
  if (!col) return null
  return col[props.periods.indexOf(p)] ?? null
}

function isCovered(w, p) {
  return cellAt(w, p) === 'covered'
}

function cellRowspan(w, p) {
  const cell = cellAt(w, p)
  return cell && cell !== 'covered' ? cell.rowspan : 1
}

function cellContent(w, p) {
  const cell = cellAt(w, p)
  if (!cell || cell === 'covered') return null
  return cell
}

function cellItems(w, p) {
  const cell = cellContent(w, p)
  return cell ? cell.items : []
}

function isOccupied(w, p) {
  return !!cellContent(w, p)
}
</script>

<style scoped>
.grid-wrap {
  overflow-x: auto;
}

.week-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
  font-size: 13px;
  color: #606266;
}

.week-select {
  height: 28px;
  padding: 0 8px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  color: #303133;
  background: #fff;
}

.week-tip {
  font-size: 12px;
  color: #909399;
}

.schedule-table {
  width: 100%;
  /* 保底宽度：窗口较窄时横向滚动，避免星期列被压到「一个字一行」 */
  min-width: 860px;
  border-collapse: collapse;
  table-layout: fixed;
}

.schedule-table th,
.schedule-table td {
  border: 1px solid #e4e7ed;
  padding: 0;
}

.schedule-table td.cell {
  height: 68px;
  vertical-align: top;
  background: #fff;
}

.schedule-table td.occupied {
  background: #fff;
}

.period-label {
  width: 70px;
  background: #f5f7fa;
  text-align: center;
  font-weight: 600;
  color: #303133;
  font-size: 13px;
}

.section-label {
  width: 46px;
  background: #fafafa;
  text-align: center;
  vertical-align: middle;
  font-size: 13px;
  font-weight: 600;
  color: #606266;
  letter-spacing: 2px;
}

.section-head {
  width: 46px;
}

.period-head {
  width: 70px;
}

.editable {
  cursor: pointer;
}

/* 同一时段多门课（走班/选修）时按卡片纵向堆叠；课程跨多节时卡片撑满合并后的格子 */
.cell-scroll {
  height: 100%;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 2px;
  overflow-y: auto;
}

.schedule-cell {
  /* 少时撑满格子高度；多时保持自然高度不收缩，由 .cell-scroll 纵向滚动 */
  flex: 1 0 auto;
  display: flex;
  flex-direction: column;
  justify-content: center;
  background: #ecf5ff;
  border-left: 3px solid #409eff;
  border-radius: 4px;
  padding: 4px 6px;
  line-height: 1.5;
}

.schedule-cell.conflict {
  background: #fef0f0;
  border-left-color: #f56c6c;
}

.course-name {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
  white-space: normal;
}

.course-meta {
  font-size: 12px;
  color: #909399;
}
</style>
