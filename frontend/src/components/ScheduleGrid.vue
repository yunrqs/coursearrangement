<template>
  <div class="grid-wrap">
    <table class="schedule-table">
      <thead>
        <tr>
          <th class="corner period-header">节次</th>
          <th v-for="w in weekdays" :key="w" class="period-header">{{ weekdayLabel(w) }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="p in periods" :key="p">
          <td class="period-header period-label">{{ `第${p}节` }}</td>
          <td
            v-for="w in weekdays"
            :key="`${w}-${p}`"
            class="cell"
            :class="{ occupied: isOccupied(w, p) }"
          >
            <template v-if="cellContent(w, p)">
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
            </template>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  items: { type: Array, default: () => [] },
  weekdays: { type: Array, default: () => [1, 2, 3, 4, 5] },
  periods: { type: Array, default: () => [1, 2, 3, 4, 5, 6, 7, 8] },
  editable: { type: Boolean, default: false }
})
const emit = defineEmits(['cell-click'])

const WEEK = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const weekdayLabel = (w) => WEEK[w - 1] || `周${w}`

// 每个 (weekday, periodIndex) 格子上的条目（含 rowspan 占位）
const grid = computed(() => {
  const map = {}
  for (const w of props.weekdays) {
    const col = new Array(props.periods.length).fill(null)
    const items = props.items
      .filter((it) => it.weekday === w)
      .sort((a, b) => a.startPeriod - b.startPeriod)
    for (const it of items) {
      const startIdx = props.periods.indexOf(it.startPeriod)
      const endIdx = props.periods.indexOf(it.endPeriod)
      if (startIdx < 0) continue
      const span = Math.max(1, (endIdx >= startIdx ? endIdx : startIdx) - startIdx + 1)
      const existing = col[startIdx]
      if (existing === null) {
        col[startIdx] = { items: [it], rowspan: span }
        for (let i = startIdx + 1; i < startIdx + span && i < col.length; i++) col[i] = 'covered'
      } else if (existing === 'covered') {
        // 起始被其它条目覆盖：作为冲突叠加到其起始格
        let s = startIdx
        while (s > 0 && col[s] === 'covered') s--
        if (col[s] && Array.isArray(col[s].items)) col[s].items.push(it)
      } else {
        existing.items.push(it)
      }
    }
    map[w] = col
  }
  return map
})

function cellContent(w, p) {
  const col = grid.value[w]
  if (!col) return null
  const idx = props.periods.indexOf(p)
  const cell = col[idx]
  if (cell === 'covered' || cell === null) return null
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

.schedule-table {
  width: 100%;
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
  width: 90px;
  background: #f5f7fa;
  text-align: center;
  font-weight: 600;
  color: #303133;
  font-size: 13px;
}

.editable {
  cursor: pointer;
}
</style>
