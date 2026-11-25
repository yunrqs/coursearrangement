import request from '@/utils/request'

// 课程计划管理（FR-3）：含 Excel 模板下载/导入/导出
export const coursePlanApi = {
  list: (params) => request.get('/course-plans', { params }),
  get: (id) => request.get(`/course-plans/${id}`),
  create: (data) => request.post('/course-plans', data),
  update: (id, data) => request.put(`/course-plans/${id}`, data),
  remove: (id) => request.delete(`/course-plans/${id}`),
  import: (data) => request.post('/course-plans/import', data),
  template: () => request.get('/course-plans/template', { responseType: 'blob' }),
  exportExcel: (params) => request.get('/course-plans/export', { params, responseType: 'blob' })
}
