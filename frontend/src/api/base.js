import { crud } from './helper'

// 基础数据（FR-4/5/6）：教师/教室/课程/教学楼
export const teacherApi = crud('teachers')
export const classroomApi = crud('classrooms')
export const courseApi = crud('courses')
export const buildingApi = crud('buildings')
