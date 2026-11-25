import request from '@/utils/request'

// 统计报表与空教室查询（FR-12）
export const statsApi = {
  overview: (params) => request.get('/stats/overview', { params }),
  hourDistribution: (params) => request.get('/stats/hour-distribution', { params }),
  classroomUtilization: (params) => request.get('/stats/classroom-utilization', { params }),
  emptyClassrooms: (params) => request.get('/classrooms/empty', { params })
}
