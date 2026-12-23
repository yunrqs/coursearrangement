import request from '@/utils/request'

// 统计报表与空教室查询（FR-12）
function mapOverview(d) {
  return {
    total: d.totalTasks,
    success: d.scheduled,
    conflict: d.conflicts,
    unassigned: d.unscheduled,
    successRate: d.successRate,
    cost: d.bestCost,
    totalSchedules: d.totalSchedules,
    totalRuns: d.totalRuns
  }
}

export const statsApi = {
  overview: async (params) => {
    const d = await request.get('/stats/dashboard', { params })
    const overview = mapOverview(d)
    try {
      const [teacherLoad, classLoad] = await Promise.all([
        request.get('/stats/hours-distribution', { params: { dimension: 'teacher' } }),
        request.get('/stats/hours-distribution', { params: { dimension: 'class' } })
      ])
      overview.teacherLoad = teacherLoad
      overview.classLoad = classLoad
    } catch (e) {
      overview.teacherLoad = []
      overview.classLoad = []
    }
    return overview
  },
  hourDistribution: (params) => request.get('/stats/hours-distribution', { params }),
  classroomUtilization: async (params) => {
    const data = await request.get('/stats/classroom-utilization', { params })
    return data.map((r) => ({ name: r.name, rate: r.utilization }))
  },
  emptyClassrooms: async (params) => {
    const { weekday, startPeriod, week } = params || {}
    const slots = await request.get('/timeslots')
    const slot = slots.find((t) => t.weekday === weekday && t.startPeriod === startPeriod)
    if (!slot) return []
    return request.get('/classrooms/free', { params: { timeslot_id: slot.id, week } })
  }
}
