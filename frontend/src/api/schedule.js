import request from '@/utils/request'

// 排课（FR-8/9/10/11）与 我的课表（场景四/六）
// 后端摘要字段（total_tasks/scheduled/conflicts/unscheduled/success_rate/best_cost）
// 映射为页面使用的字段（total/success/conflict/unassigned/successRate/cost/duration）。
function mapSummary(s) {
  if (!s) return s
  return {
    total: s.totalTasks,
    success: s.scheduled,
    conflict: s.conflicts,
    unassigned: s.unscheduled,
    successRate: s.successRate,
    cost: s.bestCost,
    duration: s.durationMs != null ? +(s.durationMs / 1000).toFixed(1) : undefined,
    unassignedReasons: (s.unscheduledReasons || []).map((r) => ({ reason: r.reason, count: 1 })),
    // 逐任务明细（课程/教师/班级/学期/状态），供排课结果与执行记录展示
    tasks: s.tasks || []
  }
}

export const scheduleApi = {
  // 触发自动排课（FR-8.1）
  generate: async (data) => {
    const res = await request.post('/schedule/generate', data)
    return { ...res, summary: mapSummary(res.summary) }
  },
  // 方案列表 / 设默认 / 删除（FR-11）
  plans: () => request.get('/schedule'),
  setDefault: (id) => request.put(`/schedule/${id}/default`),
  removePlan: (id) => request.delete(`/schedule/${id}`),
  // 课表条目（FR-9.3），dimension: class|teacher|classroom，在后端返回全量基础上做前端过滤
  items: async (id, params = {}) => {
    const { dimension, dimensionId } = params || {}
    // 学生维度由后端按选课关系过滤
    const query = dimension === 'student' && dimensionId ? { student_id: dimensionId } : undefined
    const data = await request.get(`/schedule/${id}/items`, { params: query })
    let list = Array.isArray(data) ? data : data?.list || []
    if (dimension === 'student') return { list }
    if (dimensionId) {
      if (dimension === 'teacher') list = list.filter((x) => x.teacherId === Number(dimensionId))
      else if (dimension === 'classroom') list = list.filter((x) => x.classroomId === Number(dimensionId))
      else list = list.filter((x) => x.classId === Number(dimensionId))
    }
    return { list }
  },
  // 结果摘要（FR-8.4/9.4）
  summary: async (id) => mapSummary(await request.get(`/schedule/${id}/summary`)),
  // 人工调整（FR-10.1/10.2）
  adjustItem: (id, data) => request.put(`/schedule/items/${id}`, data),
  // 冲突检测：假设把某课程排到某(时间段,教室)，返回与哪些课冲突（FR-9.2）
  conflictCheck: (data) => request.post('/schedule/items/conflict-check', data),
  // 方案内两两冲突对（用于排课结果点开查看与哪些课冲突）
  conflicts: (id) => request.get(`/schedule/${id}/conflicts`),
  // 执行记录（FR-8.5/11.4）
  runs: () => request.get('/schedule/runs'),
  runDetail: (id) => request.get(`/schedule/runs/${id}`),
  // 调课日志（FR-10.3）：全量或按方案过滤
  adjustLogs: (params) => request.get('/schedule/adjust-logs', { params }),
  // 我的课表（教师）/ 本班课表（学生），后端按当前身份返回；term 用于切换学期
  my: (params) => request.get('/me/schedule', { params }),
  myClass: (params) => request.get('/me/schedule', { params }),
  // 学生选课：本班可选课程池 / 保存我的选课
  courseOptions: () => request.get('/me/course-options'),
  saveEnrollments: (courseIds) => request.put('/me/enrollments', { courseIds }),
  // 学生导入个人课表 PDF（仅匹配本班课程并同步选课，不生成课表）
  importMyTimetable: (data) => request.post('/me/import-timetable', data)
}
