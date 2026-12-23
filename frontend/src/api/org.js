import request from '@/utils/request'
import { crud } from './helper'

// 组织架构（FR-2）：校区/学院/学段/年级/行政班
export const campusApi = crud('campuses')
export const collegeApi = crud('colleges')
export const stageApi = crud('stages')
export const gradeApi = crud('grades')
export const classApi = {
  ...crud('classes'),
  // 班级学生名单与归属调整
  students: (id) => request.get(`/classes/${id}/students`),
  assignStudents: (id, studentIds) => request.put(`/classes/${id}/students`, { userIds: studentIds })
}
