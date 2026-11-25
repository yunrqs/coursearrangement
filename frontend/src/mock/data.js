// 内置 Mock 种子数据（联调真实后端时关闭，见 .env.development 的 VITE_USE_MOCK）

// ---------- 角色 ----------
export const roles = [
  { id: 1, code: 'admin', name: '管理员', builtin: true, remark: '系统最高权限' },
  { id: 2, code: 'academic', name: '教务', builtin: true, remark: '维护排课数据与课表' },
  { id: 3, code: 'teacher', name: '教师', builtin: true, remark: '查看本人课表' },
  { id: 4, code: 'student', name: '学生', builtin: true, remark: '查看本班课表' }
]

// ---------- 权限（平铺，含 code 与归属菜单） ----------
export const permissions = [
  { id: 101, code: 'user:list', name: '用户查看', menuId: 21 },
  { id: 102, code: 'user:add', name: '用户新增', menuId: 21 },
  { id: 103, code: 'user:edit', name: '用户编辑', menuId: 21 },
  { id: 104, code: 'user:delete', name: '用户删除', menuId: 21 },
  { id: 201, code: 'role:list', name: '角色查看', menuId: 22 },
  { id: 202, code: 'role:add', name: '角色新增', menuId: 22 },
  { id: 301, code: 'permission:list', name: '权限查看', menuId: 23 },
  { id: 401, code: 'menu:list', name: '菜单查看', menuId: 24 },
  { id: 501, code: 'campus:list', name: '校区查看', menuId: 31 },
  { id: 601, code: 'teacher:list', name: '教师查看', menuId: 41 },
  { id: 701, code: 'course-plan:list', name: '课程计划查看', menuId: 5 },
  { id: 801, code: 'schedule:generate', name: '触发排课', menuId: 61 },
  { id: 802, code: 'schedule:view', name: '课表查看', menuId: 62 },
  { id: 803, code: 'schedule:plan', name: '方案管理', menuId: 63 },
  { id: 804, code: 'schedule:run', name: '执行记录', menuId: 64 },
  { id: 901, code: 'stats:view', name: '统计查看', menuId: 7 },
  { id: 1001, code: 'my:schedule', name: '我的课表', menuId: 8 },
  { id: 1002, code: 'my:class', name: '本班课表', menuId: 9 }
]

// ---------- 菜单树 ----------
export const menus = [
  { id: 1, parentId: 0, name: '仪表盘', path: '/dashboard', component: 'dashboard/index', icon: 'Odometer', type: 2, sort: 1, permission: '', visible: true, children: [] },
  {
    id: 2, parentId: 0, name: '系统管理', path: '/system', component: null, icon: 'Setting', type: 1, sort: 2, permission: '', visible: true,
    children: [
      { id: 21, parentId: 2, name: '用户管理', path: '/system/user', component: 'system/user/index', icon: 'User', type: 2, sort: 1, permission: 'user:list', visible: true },
      { id: 22, parentId: 2, name: '角色管理', path: '/system/role', component: 'system/role/index', icon: 'UserFilled', type: 2, sort: 2, permission: 'role:list', visible: true },
      { id: 23, parentId: 2, name: '权限管理', path: '/system/permission', component: 'system/permission/index', icon: 'Key', type: 2, sort: 3, permission: 'permission:list', visible: true },
      { id: 24, parentId: 2, name: '菜单管理', path: '/system/menu', component: 'system/menu/index', icon: 'Menu', type: 2, sort: 4, permission: 'menu:list', visible: true }
    ]
  },
  {
    id: 3, parentId: 0, name: '组织架构', path: '/org', component: null, icon: 'OfficeBuilding', type: 1, sort: 3, permission: '', visible: true,
    children: [
      { id: 31, parentId: 3, name: '校区管理', path: '/org/campus', component: 'org/campus', icon: 'School', type: 2, sort: 1, permission: 'campus:list', visible: true },
      { id: 32, parentId: 3, name: '学院管理', path: '/org/college', component: 'org/college', icon: 'OfficeBuilding', type: 2, sort: 2, permission: '', visible: true },
      { id: 33, parentId: 3, name: '学段管理', path: '/org/stage', component: 'org/stage', icon: 'Connection', type: 2, sort: 3, permission: '', visible: true },
      { id: 34, parentId: 3, name: '年级管理', path: '/org/grade', component: 'org/grade', icon: 'Collection', type: 2, sort: 4, permission: '', visible: true },
      { id: 35, parentId: 3, name: '行政班管理', path: '/org/class', component: 'org/class', icon: 'Grid', type: 2, sort: 5, permission: '', visible: true }
    ]
  },
  {
    id: 4, parentId: 0, name: '基础数据', path: '/base', component: null, icon: 'DataBoard', type: 1, sort: 4, permission: '', visible: true,
    children: [
      { id: 41, parentId: 4, name: '教师管理', path: '/base/teacher', component: 'base/teacher', icon: 'Avatar', type: 2, sort: 1, permission: 'teacher:list', visible: true },
      { id: 42, parentId: 4, name: '班级管理', path: '/base/class', component: 'org/class', icon: 'Grid', type: 2, sort: 2, permission: '', visible: true },
      { id: 43, parentId: 4, name: '教室管理', path: '/base/classroom', component: 'base/classroom', icon: 'House', type: 2, sort: 3, permission: '', visible: true },
      { id: 44, parentId: 4, name: '课程管理', path: '/base/course', component: 'base/course', icon: 'Notebook', type: 2, sort: 4, permission: '', visible: true }
    ]
  },
  { id: 5, parentId: 0, name: '课程计划', path: '/course-plan', component: 'course-plan/index', icon: 'Calendar', type: 2, sort: 5, permission: 'course-plan:list', visible: true, children: [] },
  {
    id: 6, parentId: 0, name: '排课管理', path: '/schedule', component: null, icon: 'Timer', type: 1, sort: 6, permission: '', visible: true,
    children: [
      { id: 61, parentId: 6, name: '排课触发', path: '/schedule/generate', component: 'schedule/generate', icon: 'MagicStick', type: 2, sort: 1, permission: 'schedule:generate', visible: true },
      { id: 62, parentId: 6, name: '课表可视化', path: '/schedule/timetable', component: 'schedule/timetable', icon: 'Grid', type: 2, sort: 2, permission: 'schedule:view', visible: true },
      { id: 63, parentId: 6, name: '方案版本', path: '/schedule/version', component: 'schedule/version', icon: 'Files', type: 2, sort: 3, permission: 'schedule:plan', visible: true },
      { id: 64, parentId: 6, name: '执行记录与调课日志', path: '/schedule/runs', component: 'schedule/runs', icon: 'Document', type: 2, sort: 4, permission: 'schedule:run', visible: true }
    ]
  },
  { id: 7, parentId: 0, name: '统计报表', path: '/stats', component: 'stats/index', icon: 'TrendCharts', type: 2, sort: 7, permission: 'stats:view', visible: true, children: [] },
  { id: 8, parentId: 0, name: '我的课表', path: '/my/schedule', component: 'my/schedule', icon: 'User', type: 2, sort: 8, permission: 'my:schedule', visible: true, children: [] },
  { id: 9, parentId: 0, name: '本班课表', path: '/my/class-schedule', component: 'my/class-schedule', icon: 'Reading', type: 2, sort: 9, permission: 'my:class', visible: true, children: [] }
]

// 各角色可见菜单 id 集合（null 表示全部）
export const roleMenuMap = {
  admin: null,
  academic: [1, 3, 31, 32, 33, 34, 35, 4, 41, 42, 43, 44, 5, 6, 61, 62, 63, 64, 7],
  teacher: [1, 8],
  student: [1, 9, 7]
}

// ---------- 组织架构 ----------
export const campuses = [
  { id: 1, name: '主校区' },
  { id: 2, name: '东校区' }
]
export const colleges = [
  { id: 1, name: '数学学院', campusId: 1 },
  { id: 2, name: '物理学院', campusId: 1 },
  { id: 3, name: '计算机学院', campusId: 2 }
]
export const stages = [
  { id: 1, name: '初中' },
  { id: 2, name: '高中' }
]
export const grades = [
  { id: 1, name: '初一', stageId: 1 },
  { id: 2, name: '初二', stageId: 1 },
  { id: 3, name: '高一', stageId: 2 },
  { id: 4, name: '高二', stageId: 2 }
]
export const classes = [
  { id: 1, name: '初一(1)班', code: 'C0101', headcount: 45, campusId: 1, collegeId: 1, gradeId: 1, forbiddenSlots: [] },
  { id: 2, name: '初一(2)班', code: 'C0102', headcount: 46, campusId: 1, collegeId: 1, gradeId: 1, forbiddenSlots: [] },
  { id: 3, name: '高一(1)班', code: 'C0301', headcount: 48, campusId: 1, collegeId: 2, gradeId: 3, forbiddenSlots: [] },
  { id: 4, name: '高一(2)班', code: 'C0302', headcount: 50, campusId: 1, collegeId: 2, gradeId: 3, forbiddenSlots: [] },
  { id: 5, name: '高二(1)班', code: 'C0401', headcount: 47, campusId: 2, collegeId: 3, gradeId: 4, forbiddenSlots: [] }
]

// ---------- 基础数据 ----------
export const buildings = [
  { id: 1, name: '一号教学楼', campusId: 1 },
  { id: 2, name: '二号教学楼', campusId: 1 },
  { id: 3, name: '实验楼', campusId: 2 }
]
export const teachers = [
  { id: 1, name: '张三', code: 'T001', title: '高级', userId: 3, dailyLimit: 4, weeklyLimit: 20, forbiddenSlots: [], preferences: [] },
  { id: 2, name: '李四', code: 'T002', title: '中级', userId: null, dailyLimit: 4, weeklyLimit: 20, forbiddenSlots: [], preferences: [] },
  { id: 3, name: '王五', code: 'T003', title: '初级', userId: null, dailyLimit: 6, weeklyLimit: 24, forbiddenSlots: [], preferences: [] },
  { id: 4, name: '赵六', code: 'T004', title: '高级', userId: null, dailyLimit: 4, weeklyLimit: 20, forbiddenSlots: [], preferences: [] }
]
export const classrooms = [
  { id: 1, name: 'A101', code: 'R001', capacity: 50, type: '普通', campusId: 1, collegeId: 1, buildingId: 1 },
  { id: 2, name: 'A102', code: 'R002', capacity: 50, type: '普通', campusId: 1, collegeId: 1, buildingId: 1 },
  { id: 3, name: 'B201', code: 'R003', capacity: 60, type: '普通', campusId: 1, collegeId: 2, buildingId: 2 },
  { id: 4, name: 'C301', code: 'R004', capacity: 40, type: '机房', campusId: 2, collegeId: 3, buildingId: 3 },
  { id: 5, name: 'C302', code: 'R005', capacity: 40, type: '实验室', campusId: 2, collegeId: 3, buildingId: 3 },
  { id: 6, name: '体育馆', code: 'R006', capacity: 200, type: '体育馆', campusId: 1, collegeId: null, buildingId: null }
]
export const courses = [
  { id: 1, code: 'C001', name: '数学', type: '普通', weeklyHours: 4 },
  { id: 2, code: 'C002', name: '语文', type: '普通', weeklyHours: 4 },
  { id: 3, code: 'C003', name: '英语', type: '普通', weeklyHours: 4 },
  { id: 4, code: 'C004', name: '计算机', type: '机房', weeklyHours: 2 },
  { id: 5, code: 'C005', name: '物理实验', type: '实验室', weeklyHours: 2 },
  { id: 6, code: 'C006', name: '体育', type: '体育馆', weeklyHours: 2 }
]

// ---------- 课程计划（排课任务） ----------
export const coursePlans = [
  { id: 1, semester: '2025-2026-1', courseId: 1, courseName: '数学', teacherId: 1, teacherName: '张三', classId: 3, className: '高一(1)班', weeklyHours: 4, priority: 1, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' },
  { id: 2, semester: '2025-2026-1', courseId: 2, courseName: '语文', teacherId: 2, teacherName: '李四', classId: 3, className: '高一(1)班', weeklyHours: 4, priority: 1, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' },
  { id: 3, semester: '2025-2026-1', courseId: 3, courseName: '英语', teacherId: 3, teacherName: '王五', classId: 3, className: '高一(1)班', weeklyHours: 4, priority: 2, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' },
  { id: 4, semester: '2025-2026-1', courseId: 4, courseName: '计算机', teacherId: 4, teacherName: '赵六', classId: 3, className: '高一(1)班', weeklyHours: 2, priority: 2, needContinuous: true, fixedSlots: [], forbiddenSlots: [], remark: '需连堂' },
  { id: 5, semester: '2025-2026-1', courseId: 5, courseName: '物理实验', teacherId: 1, teacherName: '张三', classId: 4, className: '高一(2)班', weeklyHours: 2, priority: 1, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' },
  { id: 6, semester: '2025-2026-1', courseId: 6, courseName: '体育', teacherId: 2, teacherName: '李四', classId: 4, className: '高一(2)班', weeklyHours: 2, priority: 3, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' },
  { id: 7, semester: '2025-2026-1', courseId: 1, courseName: '数学', teacherId: 3, teacherName: '王五', classId: 1, className: '初一(1)班', weeklyHours: 4, priority: 1, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' },
  { id: 8, semester: '2025-2026-1', courseId: 2, courseName: '语文', teacherId: 4, teacherName: '赵六', classId: 1, className: '初一(1)班', weeklyHours: 4, priority: 2, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' },
  { id: 9, semester: '2025-2026-1', courseId: 3, courseName: '英语', teacherId: 1, teacherName: '张三', classId: 2, className: '初一(2)班', weeklyHours: 4, priority: 2, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' },
  { id: 10, semester: '2025-2026-1', courseId: 4, courseName: '计算机', teacherId: 2, teacherName: '李四', classId: 5, className: '高二(1)班', weeklyHours: 2, priority: 2, needContinuous: false, fixedSlots: [], forbiddenSlots: [], remark: '' }
]

// ---------- 时间段（周一~周五，每天 8 节） ----------
export function genTimeslots() {
  const list = []
  let id = 1
  for (let weekday = 1; weekday <= 5; weekday++) {
    for (let period = 1; period <= 8; period++) {
      list.push({
        id: id++,
        weekday,
        startPeriod: period,
        endPeriod: period,
        isTeaching: true,
        isRest: false,
        label: `第${period}节`
      })
    }
  }
  return list
}
export const timeslots = genTimeslots()

// ---------- 系统配置 ----------
export const config = {
  rules: {
    weekendEnabled: false,
    maxContinuous: 2,
    defaultDailyLimit: 4,
    defaultWeeklyLimit: 20
  },
  switches: {
    continuousEnabled: true,
    forbiddenEnabled: true,
    priorityEnabled: true
  }
}

// ---------- 排课方案 / 课表条目 / 执行记录 / 调课日志 ----------
export const schedulePlans = [
  { id: 1, name: '2025-2026-1 秋季课表 v1', version: 'v1', semester: '2025-2026-1', isDefault: true, createdAt: '2026-11-01 10:20:00' },
  { id: 2, name: '2025-2026-1 秋季课表 v2', version: 'v2', semester: '2025-2026-1', isDefault: false, createdAt: '2026-11-10 15:00:00' }
]

// 课表条目（planId=1）。conflict=true 用于演示冲突标红
export const scheduleItems = [
  { id: 1, planId: 1, coursePlanId: 1, courseName: '数学', teacherId: 1, teacherName: '张三', classId: 3, className: '高一(1)班', classroomId: 1, classroomName: 'A101', weekday: 1, startPeriod: 1, endPeriod: 2, conflict: false },
  { id: 2, planId: 1, coursePlanId: 1, courseName: '数学', teacherId: 1, teacherName: '张三', classId: 3, className: '高一(1)班', classroomId: 1, classroomName: 'A101', weekday: 3, startPeriod: 1, endPeriod: 2, conflict: false },
  { id: 3, planId: 1, coursePlanId: 2, courseName: '语文', teacherId: 2, teacherName: '李四', classId: 3, className: '高一(1)班', classroomId: 2, classroomName: 'A102', weekday: 1, startPeriod: 3, endPeriod: 4, conflict: false },
  { id: 4, planId: 1, coursePlanId: 2, courseName: '语文', teacherId: 2, teacherName: '李四', classId: 3, className: '高一(1)班', classroomId: 2, classroomName: 'A102', weekday: 4, startPeriod: 1, endPeriod: 2, conflict: false },
  { id: 5, planId: 1, coursePlanId: 3, courseName: '英语', teacherId: 3, teacherName: '王五', classId: 3, className: '高一(1)班', classroomId: 3, classroomName: 'B201', weekday: 2, startPeriod: 1, endPeriod: 2, conflict: false },
  { id: 6, planId: 1, coursePlanId: 3, courseName: '英语', teacherId: 3, teacherName: '王五', classId: 3, className: '高一(1)班', classroomId: 3, classroomName: 'B201', weekday: 5, startPeriod: 1, endPeriod: 2, conflict: false },
  { id: 7, planId: 1, coursePlanId: 4, courseName: '计算机', teacherId: 4, teacherName: '赵六', classId: 3, className: '高一(1)班', classroomId: 4, classroomName: 'C301', weekday: 1, startPeriod: 5, endPeriod: 6, conflict: false },
  { id: 8, planId: 1, coursePlanId: 5, courseName: '物理实验', teacherId: 1, teacherName: '张三', classId: 4, className: '高一(2)班', classroomId: 5, classroomName: 'C302', weekday: 2, startPeriod: 3, endPeriod: 4, conflict: false },
  { id: 9, planId: 1, coursePlanId: 6, courseName: '体育', teacherId: 2, teacherName: '李四', classId: 4, className: '高一(2)班', classroomId: 6, classroomName: '体育馆', weekday: 3, startPeriod: 5, endPeriod: 6, conflict: false },
  { id: 10, planId: 1, coursePlanId: 7, courseName: '数学', teacherId: 3, teacherName: '王五', classId: 1, className: '初一(1)班', classroomId: 1, classroomName: 'A101', weekday: 2, startPeriod: 5, endPeriod: 6, conflict: false },
  { id: 11, planId: 1, coursePlanId: 7, courseName: '数学', teacherId: 3, teacherName: '王五', classId: 1, className: '初一(1)班', classroomId: 1, classroomName: 'A101', weekday: 4, startPeriod: 3, endPeriod: 4, conflict: false },
  { id: 12, planId: 1, coursePlanId: 8, courseName: '语文', teacherId: 4, teacherName: '赵六', classId: 1, className: '初一(1)班', classroomId: 2, classroomName: 'A102', weekday: 3, startPeriod: 5, endPeriod: 6, conflict: false },
  { id: 13, planId: 1, coursePlanId: 8, courseName: '语文', teacherId: 4, teacherName: '赵六', classId: 1, className: '初一(1)班', classroomId: 2, classroomName: 'A102', weekday: 5, startPeriod: 3, endPeriod: 4, conflict: false },
  { id: 14, planId: 1, coursePlanId: 9, courseName: '英语', teacherId: 1, teacherName: '张三', classId: 2, className: '初一(2)班', classroomId: 3, classroomName: 'B201', weekday: 1, startPeriod: 7, endPeriod: 8, conflict: false },
  { id: 15, planId: 1, coursePlanId: 10, courseName: '计算机', teacherId: 2, teacherName: '李四', classId: 5, className: '高二(1)班', classroomId: 4, classroomName: 'C301', weekday: 4, startPeriod: 5, endPeriod: 6, conflict: false },
  // 冲突示例：教师冲突（张三 周一1-2 已有数学）+ 教室冲突（A101 已被占用）
  { id: 16, planId: 1, coursePlanId: 5, courseName: '物理实验', teacherId: 1, teacherName: '张三', classId: 4, className: '高一(2)班', classroomId: 5, classroomName: 'C302', weekday: 1, startPeriod: 1, endPeriod: 2, conflict: true },
  { id: 17, planId: 1, coursePlanId: 8, courseName: '语文', teacherId: 4, teacherName: '赵六', classId: 1, className: '初一(1)班', classroomId: 1, classroomName: 'A101', weekday: 1, startPeriod: 1, endPeriod: 2, conflict: true }
]

export const scheduleRuns = [
  { id: 1, batch: 'RUN-20261101-001', planId: 1, planName: '秋季课表 v1', params: { semester: '2025-2026-1', temperature: 100 }, duration: 3.2, total: 17, success: 15, conflict: 2, unassigned: 0, cost: 12.5, status: 'success', createdAt: '2026-11-01 10:20:00' },
  { id: 2, batch: 'RUN-20261110-002', planId: 2, planName: '秋季课表 v2', params: { semester: '2025-2026-1', temperature: 100 }, duration: 2.8, total: 17, success: 17, conflict: 0, unassigned: 0, cost: 8.2, status: 'success', createdAt: '2026-11-10 15:00:00' }
]

export const adjustLogs = [
  { id: 1, planId: 1, itemId: 8, operator: '教务', before: '周二 3-4节 / C302', after: '周三 5-6节 / C302', reason: '调整冲突', createdAt: '2026-11-02 09:15:00' },
  { id: 2, planId: 1, itemId: 9, operator: '教务', before: '周三 5-6节 / 体育馆', after: '周四 7-8节 / 体育馆', reason: '体育课调至下午', createdAt: '2026-11-03 14:40:00' }
]
