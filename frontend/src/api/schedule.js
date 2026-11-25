import request from '@/utils/request'

// 排课（FR-8/9/10/11）与 我的课表（场景四/六）
export const scheduleApi = {
  // 触发自动排课（FR-8.1）
  generate: (data) => request.post('/schedule/generate', data),
  // 方案列表 / 详情 / 删除 / 设默认（FR-11）
  plans: (params) => request.get('/schedule/plans', { params }),
  planDetail: (id) => request.get(`/schedule/plans/${id}`),
  removePlan: (id) => request.delete(`/schedule/plans/${id}`),
  setDefault: (id) => request.put(`/schedule/plans/${id}/default`),
  // 课表条目（FR-9.3），dimension: class|teacher|classroom
  items: (id, params) => request.get(`/schedule/plans/${id}/items`, { params }),
  // 结果摘要（FR-8.4/9.4）
  summary: (id) => request.get(`/schedule/plans/${id}/summary`),
  // 人工调整（FR-10.1/10.2）
  adjustItem: (id, data) => request.put(`/schedule/items/${id}`, data),
  // 执行记录（FR-8.5/11.4）
  runs: (params) => request.get('/schedule/runs', { params }),
  runDetail: (id) => request.get(`/schedule/runs/${id}`),
  // 调课日志（FR-10.3）
  adjustLogs: (params) => request.get('/schedule/adjust-logs', { params }),
  // 我的课表（教师）/ 本班课表（学生）
  my: (params) => request.get('/schedule/my', { params }),
  myClass: (params) => request.get('/schedule/my-class', { params })
}
