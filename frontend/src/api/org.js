import { crud } from './helper'

// 组织架构（FR-2）：校区/学院/学段/年级/行政班
export const campusApi = crud('campuses')
export const collegeApi = crud('colleges')
export const stageApi = crud('stages')
export const gradeApi = crud('grades')
export const classApi = crud('classes')
