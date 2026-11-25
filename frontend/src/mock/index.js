import MockAdapter from 'axios-mock-adapter'
import request from '@/utils/request'
import * as db from './data'

// 联调真实后端时关闭 mock（.env.development 中 VITE_USE_MOCK=false）
const enabled = import.meta.env.VITE_USE_MOCK === 'true'

if (enabled) {
  setupMock()
}

function setupMock() {
  const mock = new MockAdapter(request, { delayResponse: 250 })

  // ---------- 内存态数据 ----------
  const users = [
    { id: 1, username: 'admin', password: 'admin123', name: '管理员', roleIds: [1], status: 1, teacherId: null, classId: null },
    { id: 2, username: 'jiaowu', password: '123456', name: '教务员', roleIds: [2], status: 1, teacherId: null, classId: null },
    { id: 3, username: 'zhang', password: '123456', name: '张三', roleIds: [3], status: 1, teacherId: 1, classId: null },
    { id: 4, username: 'student', password: '123456', name: '李小明', roleIds: [4], status: 1, teacherId: null, classId: 1 }
  ]
  const tokenMap = {} // token -> userId
  const nextId = (list) => Math.max(0, ...list.map((x) => x.id)) + 1

  // ---------- 响应构造 ----------
  const ok = (data) => [200, { code: 0, message: 'ok', data }]
  const fail = (message, code = 500) => [200, { code, message, data: null }]
  const paged = (list, params = {}) => {
    let arr = [...list]
    const keyword = params.keyword
    if (keyword) arr = arr.filter((x) => (x.name || x.username || '').includes(keyword))
    if (params.status !== undefined && params.status !== '' && params.status !== null) {
      arr = arr.filter((x) => x.status === Number(params.status))
    }
    const page = Number(params.page || 1)
    const size = Number(params.size || 10)
    return { list: arr.slice((page - 1) * size, page * size), total: arr.length }
  }

  const findRole = (id) => db.roles.find((r) => r.id === Number(id))
  const userRoles = (user) => (user.roleIds || []).map(findRole).filter(Boolean)
  const roleCodes = (user) => userRoles(user).map((r) => r.code)

  function filterMenus(menus, allowedIds) {
    if (allowedIds === null || allowedIds === undefined) return menus
    const set = new Set(allowedIds)
    return menus
      .filter((m) => set.has(m.id))
      .map((m) => ({ ...m, children: filterMenus(m.children || [], allowedIds) }))
      .map((m) => ({ ...m, children: m.children.filter((c) => set.has(c.id)) }))
  }

  function permissionsFor(roleCodeList) {
    if (roleCodeList.includes('admin')) return db.permissions.map((p) => p.code)
    const allowed = new Set()
    roleCodeList.forEach((code) => {
      const ids = db.roleMenuMap[code]
      if (ids === null) db.permissions.forEach((p) => allowed.add(p.menuId))
      else ids.forEach((id) => allowed.add(id))
    })
    return db.permissions.filter((p) => allowed.has(p.menuId)).map((p) => p.code)
  }

  function userPayload(user) {
    const codes = roleCodes(user)
    const roles = userRoles(user)
    const permissions = permissionsFor(codes)
    const menus = filterMenus(db.menus, roleMenuIds(codes))
    return { user: { id: user.id, username: user.username, name: user.name }, roles, permissions, menus }
  }

  function roleMenuIds(codes) {
    if (codes.includes('admin')) return null
    const set = new Set()
    codes.forEach((c) => {
      const ids = db.roleMenuMap[c]
      if (ids === null) return
      ids.forEach((id) => set.add(id))
    })
    return [...set]
  }

  function getToken(config) {
    const auth = config.headers?.Authorization || config.headers?.authorization || ''
    return auth.replace(/^Bearer\s+/i, '')
  }

  // ---------- 通用 CRUD 注册 ----------
  function registerCrud(resource, listRef) {
    const base = new RegExp(`/${resource}$`)
    const byId = new RegExp(`/${resource}/(\\d+)$`)

    mock.onGet(base).reply((c) => {
      const p = c.params || {}
      if (p.all === '1' || p.all === 1 || p.all === 'true') return ok(listRef)
      return ok(paged(listRef, p))
    })
    mock.onPost(base).reply((c) => {
      const body = JSON.parse(c.data || '{}')
      const id = nextId(listRef)
      listRef.push({ id, ...body })
      return ok({ id })
    })
    mock.onPut(byId).reply((c) => {
      const id = Number(c.url.match(byId)[1])
      const body = JSON.parse(c.data || '{}')
      const idx = listRef.findIndex((x) => x.id === id)
      if (idx < 0) return fail('记录不存在')
      listRef[idx] = { ...listRef[idx], ...body, id }
      return ok(listRef[idx])
    })
    mock.onDelete(byId).reply((c) => {
      const id = Number(c.url.match(byId)[1])
      const idx = listRef.findIndex((x) => x.id === id)
      if (idx < 0) return fail('记录不存在')
      listRef.splice(idx, 1)
      return ok(null)
    })
  }

  registerCrud('campuses', db.campuses)
  registerCrud('colleges', db.colleges)
  registerCrud('stages', db.stages)
  registerCrud('grades', db.grades)
  registerCrud('classes', db.classes)
  registerCrud('teachers', db.teachers)
  registerCrud('classrooms', db.classrooms)
  registerCrud('buildings', db.buildings)
  registerCrud('courses', db.courses)
  registerCrud('roles', db.roles)
  registerCrud('permissions', db.permissions)
  registerCrud('menus', db.menus)

  // ---------- 认证 ----------
  mock.onPost(/\/auth\/login$/).reply((c) => {
    const { username, password } = JSON.parse(c.data || '{}')
    const user = users.find((u) => u.username === username && u.password === password)
    if (!user) return fail('用户名或密码错误', 401)
    if (user.status === 0) return fail('账号已被禁用', 403)
    const token = `mock-token-${user.id}-${Date.now()}`
    tokenMap[token] = user.id
    return ok({ token, ...userPayload(user) })
  })

  mock.onPost(/\/auth\/logout$/).reply((c) => {
    delete tokenMap[getToken(c)]
    return ok(null)
  })

  // token 形如 mock-token-{userId}-{ts}，刷新页面后内存 tokenMap 丢失，需从 token 自身解析 userId
  const userIdFromToken = (c) => {
    const m = getToken(c).match(/^mock-token-(\d+)-/)
    return m ? Number(m[1]) : null
  }

  mock.onGet(/\/auth\/me$/).reply((c) => {
    const user = users.find((u) => u.id === userIdFromToken(c))
    if (!user) return fail('未登录或凭证失效', 401)
    return ok(userPayload(user))
  })

  mock.onPut(/\/auth\/password$/).reply((c) => {
    const user = users.find((u) => u.id === userIdFromToken(c))
    if (!user) return fail('未登录或凭证失效', 401)
    const { oldPassword, newPassword } = JSON.parse(c.data || '{}')
    if (user.password !== oldPassword) return fail('原密码错误')
    user.password = newPassword
    return ok(null)
  })

  // ---------- 用户管理 ----------
  mock.onGet(/\/users$/).reply((c) => ok(paged(users.map(({ password, ...u }) => u), c.params)))
  mock.onPost(/\/users$/).reply((c) => {
    const body = JSON.parse(c.data || '{}')
    if (users.some((u) => u.username === body.username)) return fail('用户名已存在')
    const id = nextId(users)
    users.push({ id, password: body.password || '123456', status: 1, ...body })
    return ok({ id })
  })
  mock.onPut(/\/users\/(\d+)$/).reply((c) => {
    const id = Number(c.url.match(/\/users\/(\d+)$/)[1])
    const body = JSON.parse(c.data || '{}')
    const u = users.find((x) => x.id === id)
    if (!u) return fail('用户不存在')
    Object.assign(u, body, { id })
    return ok(u)
  })
  mock.onDelete(/\/users\/(\d+)$/).reply((c) => {
    const id = Number(c.url.match(/\/users\/(\d+)$/)[1])
    const idx = users.findIndex((x) => x.id === id)
    if (idx < 0) return fail('用户不存在')
    users.splice(idx, 1)
    return ok(null)
  })
  mock.onPut(/\/users\/(\d+)\/status$/).reply((c) => {
    const id = Number(c.url.match(/\/users\/(\d+)\/status$/)[1])
    const u = users.find((x) => x.id === id)
    if (!u) return fail('用户不存在')
    u.status = JSON.parse(c.data || '{}').status
    return ok(null)
  })
  mock.onPut(/\/users\/(\d+)\/password$/).reply((c) => {
    const id = Number(c.url.match(/\/users\/(\d+)\/password$/)[1])
    const u = users.find((x) => x.id === id)
    if (!u) return fail('用户不存在')
    u.password = JSON.parse(c.data || '{}').password
    return ok(null)
  })
  mock.onPut(/\/users\/(\d+)\/roles$/).reply((c) => {
    const id = Number(c.url.match(/\/users\/(\d+)\/roles$/)[1])
    const u = users.find((x) => x.id === id)
    if (!u) return fail('用户不存在')
    u.roleIds = JSON.parse(c.data || '{}').roleIds
    return ok(null)
  })

  // 角色分配权限+菜单
  mock.onPut(/\/roles\/(\d+)\/permissions$/).reply((c) => ok(null))

  // ---------- 课程计划 ----------
  mock.onGet(/\/course-plans$/).reply((c) => {
    const p = c.params || {}
    let arr = [...db.coursePlans]
    if (p.semester) arr = arr.filter((x) => x.semester === p.semester)
    if (p.classId) arr = arr.filter((x) => x.classId === Number(p.classId))
    if (p.teacherId) arr = arr.filter((x) => x.teacherId === Number(p.teacherId))
    if (p.courseId) arr = arr.filter((x) => x.courseId === Number(p.courseId))
    return ok(paged(arr, p))
  })
  mock.onPost(/\/course-plans$/).reply((c) => {
    const body = JSON.parse(c.data || '{}')
    const id = nextId(db.coursePlans)
    const course = db.courses.find((x) => x.id === Number(body.courseId))
    const teacher = db.teachers.find((x) => x.id === Number(body.teacherId))
    const cls = db.classes.find((x) => x.id === Number(body.classId))
    db.coursePlans.push({
      id,
      courseName: course?.name || '',
      teacherName: teacher?.name || '',
      className: cls?.name || '',
      ...body
    })
    return ok({ id })
  })
  mock.onPut(/\/course-plans\/(\d+)$/).reply((c) => {
    const id = Number(c.url.match(/\/course-plans\/(\d+)$/)[1])
    const body = JSON.parse(c.data || '{}')
    const idx = db.coursePlans.findIndex((x) => x.id === id)
    if (idx < 0) return fail('记录不存在')
    db.coursePlans[idx] = { ...db.coursePlans[idx], ...body, id }
    return ok(db.coursePlans[idx])
  })
  mock.onDelete(/\/course-plans\/(\d+)$/).reply((c) => {
    const id = Number(c.url.match(/\/course-plans\/(\d+)$/)[1])
    if (db.scheduleItems.some((x) => x.coursePlanId === id)) return fail('该课程已被排课结果引用，无法删除')
    const idx = db.coursePlans.findIndex((x) => x.id === id)
    if (idx < 0) return fail('记录不存在')
    db.coursePlans.splice(idx, 1)
    return ok(null)
  })
  // Excel 模板下载
  mock.onGet(/\/course-plans\/template$/).reply(() => {
    const csv = '\uFEFF学期,课程编号,课程名称,教师工号,班级编号,周学时,优先级,连堂,备注\n2025-2026-1,C001,数学,T001,C0301,4,1,否,\n'
    return [200, new Blob([csv], { type: 'application/octet-stream' })]
  })
  mock.onPost(/\/course-plans\/import$/).reply(() => ok({ total: 5, success: 5, failed: 0 }))
  mock.onGet(/\/course-plans\/export$/).reply(() => {
    const csv = '\uFEFF学期,课程,教师,班级,周学时,优先级\n2025-2026-1,数学,张三,高一(1)班,4,1\n'
    return [200, new Blob([csv], { type: 'application/octet-stream' })]
  })

  // ---------- 时间段 ----------
  mock.onGet(/\/timeslots$/).reply(() => ok(db.timeslots))
  mock.onPost(/\/timeslots\/batch$/).reply((c) => {
    const body = JSON.parse(c.data || '{}')
    if (Array.isArray(body)) {
      db.timeslots.splice(0, db.timeslots.length, ...body)
    }
    return ok(null)
  })

  // ---------- 系统配置 ----------
  mock.onGet(/\/config$/).reply(() => ok(db.config))
  mock.onPut(/\/config$/).reply((c) => {
    const body = JSON.parse(c.data || '{}')
    Object.assign(db.config, body)
    return ok(null)
  })

  // ---------- 排课 ----------
  const weekdays = [1, 2, 3, 4, 5]
  const periods = [1, 2, 3, 4, 5, 6, 7, 8]

  function buildSummary(items) {
    const total = items.length
    const conflict = items.filter((i) => i.conflict).length
    const success = total - conflict
    return {
      total,
      success,
      conflict,
      unassigned: 0,
      successRate: total ? Math.round((success / total) * 1000) / 1000 : 0,
      unassignedReasons: [],
      cost: Math.round(conflict * 4.2 * 10) / 10,
      duration: 3.2
    }
  }

  function gridPayload(list) {
    return { weekdays, periods, list }
  }

  mock.onPost(/\/schedule\/generate$/).reply((c) => {
    const { name, semester } = JSON.parse(c.data || '{}')
    const planId = nextId(db.schedulePlans)
    const version = `v${db.schedulePlans.length + 1}`
    db.schedulePlans.push({ id: planId, name: name || `课表方案-${planId}`, version, semester, isDefault: false, createdAt: now() })
    // 复制基础条目并消除冲突（模拟一次成功的排课）
    const base = db.scheduleItems.filter((x) => x.planId === 1)
    let iid = nextId(db.scheduleItems)
    base.forEach((x) => db.scheduleItems.push({ ...x, id: iid++, planId, conflict: false }))
    const runId = nextId(db.scheduleRuns)
    const summary = buildSummary(db.scheduleItems.filter((x) => x.planId === planId))
    db.scheduleRuns.push({ id: runId, batch: `RUN-${Date.now()}`, planId, planName: name, params: { semester, temperature: 100 }, duration: summary.duration, total: summary.total, success: summary.success, conflict: summary.conflict, unassigned: summary.unassigned, cost: summary.cost, status: 'success', createdAt: now() })
    return ok({ planId, summary })
  })

  mock.onGet(/\/schedule\/plans$/).reply(() => ok(db.schedulePlans))
  mock.onGet(/\/schedule\/plans\/(\d+)$/).reply((c) => {
    const id = Number(c.url.match(/\/schedule\/plans\/(\d+)$/)[1])
    return ok(db.schedulePlans.find((x) => x.id === id) || null)
  })
  mock.onDelete(/\/schedule\/plans\/(\d+)$/).reply((c) => {
    const id = Number(c.url.match(/\/schedule\/plans\/(\d+)$/)[1])
    const pi = db.schedulePlans.findIndex((x) => x.id === id)
    if (pi >= 0) db.schedulePlans.splice(pi, 1)
    for (let i = db.scheduleItems.length - 1; i >= 0; i--) {
      if (db.scheduleItems[i].planId === id) db.scheduleItems.splice(i, 1)
    }
    return ok(null)
  })
  mock.onPut(/\/schedule\/plans\/(\d+)\/default$/).reply((c) => {
    const id = Number(c.url.match(/\/schedule\/plans\/(\d+)\/default$/)[1])
    db.schedulePlans.forEach((x) => (x.isDefault = x.id === id))
    return ok(null)
  })
  mock.onGet(/\/schedule\/plans\/(\d+)\/items$/).reply((c) => {
    const id = Number(c.url.match(/\/schedule\/plans\/(\d+)\/items$/)[1])
    const p = c.params || {}
    let list = db.scheduleItems.filter((x) => x.planId === id)
    const dim = p.dimension
    const dimId = Number(p.dimensionId)
    if (dim === 'class' && dimId) list = list.filter((x) => x.classId === dimId)
    if (dim === 'teacher' && dimId) list = list.filter((x) => x.teacherId === dimId)
    if (dim === 'classroom' && dimId) list = list.filter((x) => x.classroomId === dimId)
    if (p.weekday) list = list.filter((x) => x.weekday === Number(p.weekday))
    return ok(gridPayload(list))
  })
  mock.onGet(/\/schedule\/plans\/(\d+)\/summary$/).reply((c) => {
    const id = Number(c.url.match(/\/schedule\/plans\/(\d+)\/summary$/)[1])
    return ok(buildSummary(db.scheduleItems.filter((x) => x.planId === id)))
  })

  // 人工调整 + 冲突检测
  mock.onPut(/\/schedule\/items\/(\d+)$/).reply((c) => {
    const id = Number(c.url.match(/\/schedule\/items\/(\d+)$/)[1])
    const body = JSON.parse(c.data || '{}')
    const item = db.scheduleItems.find((x) => x.id === id)
    if (!item) return fail('条目不存在')

    let weekday = item.weekday
    let startPeriod = item.startPeriod
    let endPeriod = item.endPeriod
    if (body.timeSlotId) {
      const ts = db.timeslots.find((x) => x.id === Number(body.timeSlotId))
      if (ts) {
        weekday = ts.weekday
        startPeriod = ts.startPeriod
        endPeriod = ts.endPeriod
      }
    }
    let classroomId = item.classroomId
    let classroomName = item.classroomName
    if (body.classroomId) {
      const cr = db.classrooms.find((x) => x.id === Number(body.classroomId))
      if (cr) {
        classroomId = cr.id
        classroomName = cr.name
      }
    }

    const candidate = { ...item, weekday, startPeriod, endPeriod, classroomId, classroomName }
    const conflicts = detectConflicts(candidate)

    if (conflicts.length && !body.force) {
      return ok({ conflict: true, conflicts, item })
    }
    Object.assign(item, { weekday, startPeriod, endPeriod, classroomId, classroomName, conflict: conflicts.length > 0 })
    db.adjustLogs.unshift({ id: nextId(db.adjustLogs), planId: item.planId, itemId: id, operator: '教务', before: '-', after: `周${'一二三四五'[weekday - 1]} ${startPeriod}-${endPeriod}节 / ${classroomName}`, reason: '人工调课', createdAt: now() })
    return ok({ conflict: conflicts.length > 0, conflicts, item })
  })

  function overlap(a, b) {
    return a.weekday === b.weekday && a.startPeriod <= b.endPeriod && b.startPeriod <= a.endPeriod
  }
  function detectConflicts(item) {
    const conflicts = []
    const others = db.scheduleItems.filter((x) => x.planId === item.planId && x.id !== item.id)
    if (others.some((x) => x.teacherId === item.teacherId && overlap(x, item))) {
      conflicts.push({ code: 'H1', message: `教师${item.teacherName}该时段已有课程` })
    }
    if (others.some((x) => x.classId === item.classId && overlap(x, item))) {
      conflicts.push({ code: 'H2', message: `班级${item.className}该时段已有课程` })
    }
    if (others.some((x) => x.classroomId === item.classroomId && overlap(x, item))) {
      conflicts.push({ code: 'H3', message: `教室${item.classroomName}该时段已被占用` })
    }
    const cls = db.classes.find((x) => x.id === item.classId)
    const cr = db.classrooms.find((x) => x.id === item.classroomId)
    if (cls && cr && cls.headcount > cr.capacity) {
      conflicts.push({ code: 'H4', message: `教室容量(${cr.capacity})小于班级人数(${cls.headcount})` })
    }
    const cp = db.coursePlans.find((x) => x.id === item.coursePlanId)
    const course = cp && db.courses.find((x) => x.id === cp.courseId)
    if (course && cr && course.type !== '普通' && course.type !== cr.type) {
      conflicts.push({ code: 'H5', message: `课程需${course.type}教室，当前为${cr.type}` })
    }
    return conflicts
  }

  mock.onGet(/\/schedule\/runs$/).reply((c) => ok(paged(db.scheduleRuns, c.params)))
  mock.onGet(/\/schedule\/runs\/(\d+)$/).reply((c) => {
    const id = Number(c.url.match(/\/schedule\/runs\/(\d+)$/)[1])
    return ok(db.scheduleRuns.find((x) => x.id === id) || null)
  })
  mock.onGet(/\/schedule\/adjust-logs$/).reply((c) => {
    let arr = db.adjustLogs
    if (c.params?.planId) arr = arr.filter((x) => x.planId === Number(c.params.planId))
    return ok(paged(arr, c.params))
  })

  // 我的课表 / 本班课表
  mock.onGet(/\/schedule\/my$/).reply((c) => {
    const user = users.find((u) => u.id === userIdFromToken(c))
    if (!user) return fail('未登录', 401)
    const list = db.scheduleItems.filter((x) => x.teacherId === user.teacherId)
    return ok(gridPayload(list))
  })
  mock.onGet(/\/schedule\/my-class$/).reply((c) => {
    const user = users.find((u) => u.id === userIdFromToken(c))
    if (!user) return fail('未登录', 401)
    const list = db.scheduleItems.filter((x) => x.classId === user.classId)
    return ok(gridPayload(list))
  })

  // ---------- 统计与空教室 ----------
  const hours = (item) => item.endPeriod - item.startPeriod + 1

  mock.onGet(/\/stats\/overview$/).reply(() => {
    const items = db.scheduleItems.filter((x) => x.planId === 1)
    return ok({
      ...buildSummary(items),
      teacherLoad: db.teachers.map((t) => ({
        name: t.name,
        hours: items.filter((x) => x.teacherId === t.id).reduce((s, x) => s + hours(x), 0)
      })),
      classLoad: db.classes.map((k) => ({
        name: k.name,
        hours: items.filter((x) => x.classId === k.id).reduce((s, x) => s + hours(x), 0)
      }))
    })
  })
  mock.onGet(/\/stats\/hour-distribution$/).reply((c) => {
    const p = c.params || {}
    const items = db.scheduleItems.filter((x) => x.planId === 1)
    if (p.dimension === 'teacher') {
      return ok(db.teachers.map((t) => ({ name: t.name, hours: items.filter((x) => x.teacherId === t.id).reduce((s, x) => s + hours(x), 0) })))
    }
    if (p.dimension === 'classroom') {
      return ok(db.classrooms.map((r) => ({ name: r.name, hours: items.filter((x) => x.classroomId === r.id).reduce((s, x) => s + hours(x), 0) })))
    }
    return ok(db.classes.map((k) => ({ name: k.name, hours: items.filter((x) => x.classId === k.id).reduce((s, x) => s + hours(x), 0) })))
  })
  mock.onGet(/\/stats\/classroom-utilization$/).reply(() => {
    const items = db.scheduleItems.filter((x) => x.planId === 1)
    const totalHours = weekdays.length * periods.length
    return ok(
      db.classrooms.map((r) => {
        const used = items.filter((x) => x.classroomId === r.id).reduce((s, x) => s + hours(x), 0)
        return { name: r.name, rate: Math.round((used / totalHours) * 100) / 100, used }
      })
    )
  })
  mock.onGet(/\/classrooms\/empty$/).reply((c) => {
    const p = c.params || {}
    const weekday = Number(p.weekday)
    const startPeriod = Number(p.startPeriod)
    const endPeriod = Number(p.endPeriod)
    const occupied = new Set(
      db.scheduleItems
        .filter((x) => x.planId === 1 && x.weekday === weekday && x.startPeriod <= endPeriod && startPeriod <= x.endPeriod)
        .map((x) => x.classroomId)
    )
    return ok(db.classrooms.filter((x) => !occupied.has(x.id)))
  })

  function now() {
    const d = new Date()
    const pad = (n) => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
  }
}
