import http from './http'

// 课程接口
export const courseApi = {
  list: (params) => http.get('/courses', { params }),
  create: (data) => http.post('/courses', data),
  update: (id, data) => http.put(`/courses/${id}`, data),
  remove: (id) => http.delete(`/courses/${id}`)
}

// 教师接口
export const teacherApi = {
  list: () => http.get('/teachers'),
  create: (data) => http.post('/teachers', data),
  update: (id, data) => http.put(`/teachers/${id}`, data),
  remove: (id) => http.delete(`/teachers/${id}`)
}

// 班级接口
export const classApi = {
  list: () => http.get('/classes'),
  create: (data) => http.post('/classes', data),
  update: (id, data) => http.put(`/classes/${id}`, data),
  remove: (id) => http.delete(`/classes/${id}`)
}

// 教室接口
export const classroomApi = {
  list: () => http.get('/classrooms'),
  create: (data) => http.post('/classrooms', data),
  update: (id, data) => http.put(`/classrooms/${id}`, data),
  remove: (id) => http.delete(`/classrooms/${id}`)
}

// 排课接口
export const scheduleApi = {
  // 触发自动排课（算法）
  generate: (data) => http.post('/schedule/generate', data),
  // 查看某方案课表
  detail: (scheduleId) => http.get(`/schedule/${scheduleId}`),
  list: () => http.get('/schedule')
}