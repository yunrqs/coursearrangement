# 接口契约文档

前后端联调的接口约定。所有接口前缀 `/api`，返回 JSON。

> 状态说明：字段命名与接口以后端 `backend/app/schemas/`、`backend/app/models/` 为准。标注「已实现」为当前后端已提供；标注「规划中」为需求分析要求、但后端尚未实现，联调以实际代码为准。

## 通用约定

- 成功返回业务数据（对象或数组），HTTP 状态码 200；删除成功返回 `{"message": "删除成功"}`。
- 失败返回 `{"detail": "错误信息"}`，状态码 400 / 404 / 401 / 403 / 409。
- **鉴权（已实现）**：除 `POST /auth/login` 外，所有接口需在请求头携带 `Authorization: Bearer <access_token>`。token 由登录接口签发。
- 分页（规划中）：当前列表接口返回纯数组，不做分页。
- 前端通过 vite 代理把 `/api` 转发到后端 `http://127.0.0.1:8000`。

---

## 1. 认证与 RBAC（已实现）

### 1.1 认证

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/login` | 登录，返回 `{access_token, token_type, user}` |
| POST | `/api/auth/logout` | 登出（无状态 JWT，前端清除 token 即可） |
| GET | `/api/auth/me` | 当前登录用户信息，返回 `{user, roles, permissions, menus}` |

登录请求体 `{"username": "admin", "password": "123456"}`，响应：

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "user": { "id": 1, "username": "admin", "real_name": "系统管理员", "role": "admin", "status": 1 }
}
```

`UserRead` 字段：`id`、`username`、`real_name`、`role`（admin/registrar/teacher/student）、`status`（1 启用 / 0 禁用）、`last_login_at`。

### 1.2 用户管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/users` | 用户列表 |
| POST | `/api/users` | 新增用户（含 `password`） |
| PUT | `/api/users/{id}` | 更新用户（`password` 可选，提供则重置） |
| DELETE | `/api/users/{id}` | 删除用户（解除教师引用与角色关联） |
| PUT | `/api/users/{id}/roles` | 分配角色，body `{"role_ids": [1,2]}` |

### 1.3 角色 / 权限 / 菜单

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST/PUT/DELETE | `/api/roles` | 角色 CRUD（内置管理员/教务/教师/学生） |
| GET/POST/PUT/DELETE | `/api/permissions` | 权限点 CRUD |
| GET/POST/PUT/DELETE | `/api/menus` | 菜单 CRUD |
| GET | `/api/roles/{id}/permissions` | 查询角色权限点 |
| PUT | `/api/roles/{id}/permissions` | 分配权限点（限 admin），body `{"permission_ids": []}` |
| GET | `/api/roles/{id}/menus` | 查询角色菜单 |
| PUT | `/api/roles/{id}/menus` | 分配菜单（限 admin），body `{"menu_ids": []}` |

`RoleRead` 字段：`id`、`code`、`name`、`data_scope`、`sort_no`、`status`。
`PermissionRead` 字段：`id`、`code`、`name`、`type`、`resource_path`、`http_method`、`status`。
`MenuRead` 字段：`id`、`code`、`parent_id`、`name`、`type`、`route_name`、`route_path`、`component_path`、`icon`、`permission_code`、`is_hidden`、`sort_no`、`status`。

---

## 2. 组织架构（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST/PUT/DELETE | `/api/campuses` | 校区 |
| GET/POST/PUT/DELETE | `/api/colleges` | 学院（`campus_id` 归属校区） |
| GET/POST/PUT/DELETE | `/api/stages` | 学段 |
| GET/POST/PUT/DELETE | `/api/grades` | 年级（`stage_id`/`campus_id`/`entry_year`） |

字段：`Campus`（code/name/address/sort_no/status）、`College`（+campus_id）、`Stage`（code/name/level/status）、`Grade`（+stage_id/campus_id/entry_year/status）。

---

## 3. 教师 Teacher（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/teachers` | 教师列表 |
| POST | `/api/teachers` | 新增教师 |
| PUT | `/api/teachers/{id}` | 更新教师 |
| DELETE | `/api/teachers/{id}` | 删除教师 |

字段：`id`、`name`、`code`(工号，唯一)、`title`(职称)、`user_id`(关联账号)、`max_day_hours`/`max_week_hours`(课时上限)、`forbidden_time_slots`(JSON 数组字符串，如 `"[1,3,5]"`)、`campus_id`/`college_id`。

---

## 4. 班级 Class（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/classes` | 班级列表 |
| POST | `/api/classes` | 新增班级 |
| PUT | `/api/classes/{id}` | 更新班级 |
| DELETE | `/api/classes/{id}` | 删除班级 |

字段：`id`、`name`、`code`(唯一)、`student_count`(人数)、`forbidden_time_slots`(JSON 数组)、`campus_id`/`college_id`/`stage_id`/`grade_id`。

---

## 5. 教室 Classroom（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/classrooms` | 教室列表 |
| POST | `/api/classrooms` | 新增教室 |
| PUT | `/api/classrooms/{id}` | 更新教室 |
| DELETE | `/api/classrooms/{id}` | 删除教室 |

字段：`id`、`name`、`code`(唯一)、`capacity`(容量)、`room_type`(普通/机房/实验室/体育馆)、`building`(教学楼)、`floor_no`(楼层)、`campus_id`/`college_id`。

---

## 6. 课程 Course（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/courses` | 课程列表，支持 `term`/`class_id`/`teacher_id`/`keyword` 筛选 |
| POST | `/api/courses` | 新增课程（编号唯一校验，限 admin/registrar） |
| PUT | `/api/courses/{id}` | 更新课程（编号唯一校验） |
| DELETE | `/api/courses/{id}` | 删除课程（被排课结果引用则拒绝） |
| GET | `/api/courses/template` | 下载 Excel 导入模板 |
| POST | `/api/courses/import` | 批量导入（`multipart/form-data` 上传 `file`），返回 `{total, created, errors}` |

字段：`id`、`name`、`code`(课程编号，唯一)、`teacher_id`、`class_id`、`weekly_hours`(周学时)、`need_room_type`、`term`(学期)、`priority_level`(优先级)、`need_continuous`/`continuous_size`(连堂)、`need_fixed_time`/`fixed_weekday`/`fixed_period`(固定时间)、`need_fixed_room`/`fixed_room_id`(固定教室)、`allow_conflict`(允许冲突)。

Excel 模板表头：`课程名称、课程编号、任课教师工号、班级编号、周学时、所需教室类型、学期、优先级、是否连堂、连堂节数`。

---

## 7. 时间段与系统配置（已实现）

### 7.1 时间段 TimeSlot

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/timeslots` | 时间段列表 |
| POST | `/api/timeslots` | 新增时间段 |
| PUT | `/api/timeslots/{id}` | 更新时间段 |
| DELETE | `/api/timeslots/{id}` | 删除时间段 |

字段：`id`、`day_of_week`(1=周一…7=周日)、`start_period`、`end_period`、`is_teaching`(可排教学片)、`is_fixed_rest`(固定休息)、`label`(计算属性，如「周1 1-2节」)。

### 7.2 系统配置

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/PUT | `/api/config/rules` | 排课规则（周末开关、连堂上限、默认日/周课时上限） |
| GET/PUT | `/api/config/switches` | 功能开关 |

默认规则：`allow_weekend=false`、`max_continuous_size=2`、`default_max_day_hours=6`、`default_max_week_hours=20`。
默认开关：`enable_priority/enable_continuous/enable_fixed_time/enable_teacher_preference` 均 true。

---

## 8. 排课 Schedule（核心，已实现）

### 8.1 触发自动排课

`POST /api/schedule/generate`

请求体：

```json
{ "name": "自动排课方案", "term": "2025-2026-1", "initial_temp": null, "cooling_rate": null, "max_iterations": null }
```

响应（`ScheduleGenerateResponse`）：

```json
{
  "schedule": { "id": 1, "name": "自动排课方案", "version": 1, "is_default": true, "created_at": "..." },
  "summary": {
    "total_tasks": 4,
    "scheduled": 4,
    "conflicts": 0,
    "unscheduled": 0,
    "success_rate": 1.0,
    "unscheduled_reasons": [],
    "best_cost": 3.0
  }
}
```

`unscheduled_reasons` 每项 `{course_id, reason}`，reason 编码：`NO_SUITABLE_ROOM`、`NO_CONTINUOUS_SLOT`、`FIXED_TIME_UNSATISFIABLE`、`FORBIDDEN_SLOT`、`NO_TEACHING_SLOT`、`CONFLICT`。

### 8.2 方案与条目

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/schedule` | 排课方案列表 |
| GET | `/api/schedule/{id}/items` | 某方案课表条目（含课程/教师/班级/教室/时间段名称） |
| PUT | `/api/schedule/{id}/default` | 设为默认（当前生效）方案 |

`ScheduleItemDetailRead` 字段：`id`、`schedule_id`、`course_id`、`course_name`、`course_code`、`teacher_id`、`teacher_name`、`class_id`、`class_name`、`timeslot_id`、`day_of_week`、`start_period`、`end_period`、`classroom_id`、`classroom_name`、`room_type`。

### 8.3 人工调整与冲突检测

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/schedule/items/conflict-check` | 冲突检测，body `{schedule_id, course_id, timeslot_id, classroom_id}`，返回 `{has_conflict, conflicts[]}` |
| PUT | `/api/schedule/items/{id}` | 调课（body `{timeslot_id, classroom_id}`，限 admin/registrar），冲突返回 409 + 冲突列表 |
| GET | `/api/schedule/{id}/adjust-logs` | 调课日志 |

冲突类型编码：`TEACHER_CONFLICT`、`CLASS_CONFLICT`、`CLASSROOM_CONFLICT`、`CLASSROOM_CAPACITY`、`ROOM_TYPE_MISMATCH`、`FIXED_TIME`、`FIXED_ROOM`、`TEACHER_FORBIDDEN`、`CLASS_FORBIDDEN`、`NOT_TEACHING_SLOT`、`CONTINUOUS`。

### 8.4 执行记录

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/schedule/runs` | 排课执行记录列表 |
| GET | `/api/schedule/runs/{id}` | 执行记录明细 |

`ScheduleRunLogRead` 字段：`id`、`batch`(批次号)、`schedule_id`、`params`(JSON 字符串)、`summary`(JSON 字符串)、`duration_ms`(耗时)、`created_at`。

---

## 9. 统计报表与空教室（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/stats/hours-distribution?dimension=teacher\|class\|classroom&schedule_id=` | 课时分布 |
| GET | `/api/stats/classroom-utilization?schedule_id=` | 教室利用率 |
| GET | `/api/stats/dashboard?schedule_id=` | 综合看板（成功/冲突/成功率/代价 + 方案与执行记录数） |
| GET | `/api/classrooms/free?timeslot_id=&schedule_id=` | 空教室查询 |

说明：`schedule_id` 缺省时取当前默认方案。

---

## 10. 课表视图（规划中）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/schedule/{id}/view` | 按 `dimension=teacher/class/classroom` 查看课表 |
| GET | `/api/me/schedule` | 本人课表（教师返回本人，学生返回本班） |

---

## 统一定位

- 排课算法输入输出格式见 `backend/app/algorithm/scheduler.py` 顶部 docstring 与 `CourseInput`/`RoomInput`/`SlotInput`/`Lesson` 数据类。
- 响应字段定义以 `backend/app/schemas/` 与 `backend/app/models/` 为准，本文档与之保持一致。
