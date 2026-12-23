// 排课任务状态与原因的中文文案
export const STATUS_TEXT = {
  SCHEDULED: '排课成功',
  CONFLICT: '存在冲突',
  NO_SUITABLE_ROOM: '无匹配教室',
  NO_CONTINUOUS_SLOT: '无可用连堂时段',
  NO_TEACHING_SLOT: '无可排时段',
  FIXED_TIME_UNSATISFIABLE: '固定时间不可用',
  FORBIDDEN_SLOT: '教师/班级禁排时段覆盖'
}

export const STATUS_TAG = {
  SCHEDULED: 'success',
  CONFLICT: 'danger'
}

export function statusText(status) {
  return STATUS_TEXT[status] || status || '-'
}

export function statusTag(status) {
  return STATUS_TAG[status] || 'warning'
}
