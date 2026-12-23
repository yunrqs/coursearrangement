<template>
  <el-select
    :model-value="selectedKeys"
    multiple
    clearable
    collapse-tags
    collapse-tags-tooltip
    placeholder="选择禁排时段（可多选）"
    style="width: 100%"
    @update:model-value="onChange"
  >
    <el-option v-for="ts in timeslots" :key="ts.id" :label="slotLabel(ts)" :value="ts.id" />
  </el-select>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { timeslotApi } from '@/api/timeslot'
import { toList } from '@/api/helper'

// v-model 为时间段 id 数组，与后端 forbidden_time_slots 的 JSON 数组一致
const props = defineProps({
  modelValue: { type: Array, default: () => [] }
})
const emit = defineEmits(['update:modelValue'])

const timeslots = ref([])
const WEEK = '一二三四五六日'

const slotLabel = (ts) => `周${WEEK[(ts.weekday || 1) - 1]} 第${ts.startPeriod}节`

const selectedKeys = computed(() =>
  (props.modelValue || [])
    .map((s) => (typeof s === 'object' && s !== null ? s.id : s))
    .filter((v) => v !== undefined && v !== null)
)

function onChange(keys) {
  emit('update:modelValue', [...(keys || [])])
}

onMounted(async () => {
  timeslots.value = toList(await timeslotApi.list())
})
</script>
