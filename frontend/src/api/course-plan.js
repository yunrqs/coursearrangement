import request from '@/utils/request'

// 课程计划 / 配课管理（FR-3）：后端统一挂在 /courses 下，含 Excel 模板、导入与导出
export const coursePlanApi = {
  list: (params) => request.get('/courses', { params }),
  get: (id) => request.get(`/courses/${id}`),
  create: (data) => request.post('/courses', data),
  update: (id, data) => request.put(`/courses/${id}`, data),
  remove: (id) => request.delete(`/courses/${id}`),
  import: (data) => request.post('/courses/import', data),
  // 导入教务系统导出的班级课表（.xls/.xlsx），仅提取课程进入课程计划，不生成课表
  importClassTimetable: (data) => request.post('/courses/import-class-timetable', data),
  template: () => request.get('/courses/template', { responseType: 'blob' }),
  exportExcel: (params) => request.get('/courses/export', { params, responseType: 'blob' })
}
