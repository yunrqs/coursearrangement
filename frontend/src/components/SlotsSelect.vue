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
    <el-option v-for="ts in timeslots" :key="ts.id" :label="slotLabel(ts)" :value="key(ts)" />
  </el-select>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { timeslotApi } from '@/api/timeslot'

const props = defineProps({
  modelValue: { type: Array, default: () => [] }
})
const emit = defineEmits(['update:modelValue'])

const timeslots = ref([])
const WEEK = '一二三四五六日'

const key = (ts) => `${ts.weekday}-${ts.startPeriod}`
const slotLabel = (ts) => `周${WEEK[ts.weekday - 1]} 第${ts.startPeriod}节`

const selectedKeys = computed(() => (props.modelValue || []).map((s) => `${s.weekday}-${s.startPeriod}`))

function onChange(keys) {
  const arr = (keys || []).map((k) => {
    const [weekday, startPeriod] = k.split('-').map(Number)
    return { weekday, startPeriod, endPeriod: startPeriod }
  })
  emit('update:modelValue', arr)
}

onMounted(async () => {
  timeslots.value = await timeslotApi.list()
})
</script>
