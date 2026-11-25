import request from '@/utils/request'

// 时间段管理（FR-7.1/7.2）
export const timeslotApi = {
  list: (params) => request.get('/timeslots', { params }),
  create: (data) => request.post('/timeslots', data),
  update: (id, data) => request.put(`/timeslots/${id}`, data),
  remove: (id) => request.delete(`/timeslots/${id}`),
  batchSave: (data) => request.post('/timeslots/batch', data)
}
