# 接口契约文档

前后端联调的接口约定。所有接口前缀 `/api`，返回 JSON。

> 状态说明：字段命名与接口以后端 `backend/app/schemas/`、`backend/app/models/` 为准。标注「已实现」为当前后端已提供；标注「规划中」为需求分析要求、但后端尚未实现，联调以实际代码为准。

## 通用约定

- 成功返回业务数据（对象或数组），HTTP 状态码 200；删除成功返回 `{"message": "删除成功"}`。
- 失败返回 `{"detail": "错误信息"}`，状态码 400 / 404。
- 鉴权（规划中）：需求分析要求所有业务接口鉴权并按 RBAC 隔离，当前后端未接入登录与鉴权中间件。
- 分页（规划中）：当前列表接口返回纯数组，不做分页。
- 前端通过 vite 代理把 `/api` 转发到后端 `http://127.0.0.1:8000`。

## 1. 认证与 RBAC（规划中）

`User` 模型已存在（字段：`id`、`username`、`password_hash`、`role`、`real_name`，角色取 `admin`/`registrar`/`teacher`，其中学生角色为规划扩展），但登录/用户/角色/权限/菜单接口均未实现。

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/login` | 登录，返回会话凭证 |
| POST | `/api/auth/logout` | 登出 |
| GET | `/api/auth/me` | 当前登录用户信息与权限 |
| GET/POST/PUT/DELETE | `/api/users` | 用户增删改查 |
| GET/POST/PUT/DELETE | `/api/roles` | 角色增删改查（内置管理员、教务、教师、学生） |
| PUT | `/api/roles/{id}/permissions` | 为角色分配权限点 |
| GET/POST/PUT/DELETE | `/api/permissions`、`/api/menus` | 权限点与菜单管理 |

说明：前端按「角色—权限—菜单」渲染路由与按钮，接口侧做细粒度鉴权。

## 2. 组织架构（规划中）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/POST/PUT/DELETE | `/api/campuses` | 校区 |
| GET/POST/PUT/DELETE | `/api/colleges` | 学院（归属校区） |
| GET/POST/PUT/DELETE | `/api/stages` | 学段 |
| GET/POST/PUT/DELETE | `/api/grades` | 年级（归属学段） |

## 3. 教师 Teacher（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/teachers` | 教师列表 |
| POST | `/api/teachers` | 新增教师 |
| PUT | `/api/teachers/{id}` | 更新教师 |
| DELETE | `/api/teachers/{id}` | 删除教师 |

字段（与 `TeacherRead`/`TeacherCreate` 一致）：`id`、`name`、`code`(工号，唯一)、`title`(职称，可选)、`user_id`(可选，关联 `users.id`)

```json
{
  "id": 1,
  "name": "张伟",
  "code": "T001",
  "title": "教授",
  "user_id": null
}
```

说明：需求分析 FR-4.3/4.4 的教师禁排时间、日/周课时上限为规划中，模型注释已预留（拟独立表）。

## 4. 班级 Class（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/classes` | 班级列表 |
| POST | `/api/classes` | 新增班级 |
| PUT | `/api/classes/{id}` | 更新班级 |
| DELETE | `/api/classes/{id}` | 删除班级 |

字段：`id`、`name`、`code`(班级编号，唯一)、`student_count`(人数)

说明：需求分析 FR-6.3 班级禁排时间为规划中。

## 5. 教室 Classroom（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/classrooms` | 教室列表 |
| POST | `/api/classrooms` | 新增教室 |
| PUT | `/api/classrooms/{id}` | 更新教室 |
| DELETE | `/api/classrooms/{id}` | 删除教室 |

字段：`id`、`name`、`code`(唯一)、`capacity`(容量)、`room_type`(类型：普通/机房/实验室/体育馆)

说明：需求分析 FR-5.3 教室归属校区/学院/教学楼为规划中。

## 6. 课程 Course（已实现）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/courses` | 课程列表 |
| POST | `/api/courses` | 新增课程 |
| PUT | `/api/courses/{id}` | 更新课程 |
| DELETE | `/api/courses/{id}` | 删除课程 |

字段：`id`、`name`、`code`(课程编号，唯一)、`teacher_id`、`class_id`、`weekly_hours`(周学时)、`need_room_type`(所需教室类型，可选)

```json
{
  "id": 1,
  "name": "数据结构",
  "code": "C001",
  "teacher_id": 1,
  "class_id": 1,
  "weekly_hours": 4,
  "need_room_type": null
}
```

说明：
- Excel 模板下载与批量导入（FR-3.4）、按学期隔离（FR-3.3）、优先级（FR-3.6）为规划中。
- 删除课程被排课结果引用的校验（FR-3.7）为规划中，当前删除直接执行。

## 7. 时间段与系统配置

### 7.1 时间段 TimeSlot（模型已定义，接口待实现）

`TimeSlot` 模型字段：`id`、`day_of_week`(1=周一 … 7=周日)、`start_period`(起始节次)、`end_period`(结束节次)；另含计算属性 `label`（形如「周1 1-2节」，服务端算、不落库）。

`GET /api/timeslots`（待实现）：返回全部时间段；`seed.py` 已预设周一~周五、每天 4 大节（1-2、3-4、5-6、7-8 节）共 20 个时段。

说明：需求分析 FR-7.1 的「可排 / 固定休息」区分字段为规划中，当前模型未含 `is_teaching`/`is_fixed_rest`。

### 7.2 系统配置（规划中）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET/PUT | `/api/config/rules` | 排课规则（周末开关、连堂上限、默认日/周课时上限） |
| GET/PUT | `/api/config/switches` | 功能开关 |

## 8. 排课 Schedule（核心）

### 8.1 触发自动排课（已实现）

`POST /api/schedule/generate`

请求体：

```json
{ "name": "自动排课方案" }
```

响应（`ScheduleRead`）：

```json
{
  "id": 1,
  "name": "自动排课方案",
  "version": 1,
  "is_default": false,
  "created_at": "2026-09-24T10:00:00"
}
```

说明：接口读取库中全部课程/教室/时间段，运行模拟退火算法，把排课结果写入 `schedule_items` 表。需求分析 FR-8.4 的结果摘要（成功/冲突/未排数及原因）为规划中，当前响应不含 `summary`。

### 8.2 排课方案列表（已实现）

`GET /api/schedule` → 返回 `ScheduleRead` 数组。

### 8.3 查看某方案课表条目（待实现）

`GET /api/schedule/{id}/items` → 返回该方案的 `ScheduleItem` 数组，字段（`ScheduleItemRead`）：

```json
{
  "id": 1,
  "schedule_id": 1,
  "course_id": 1,
  "timeslot_id": 3,
  "classroom_id": 2
}
```

> 前端展示课表需按 `timeslot_id` 展开成「周 × 节次」网格，需配合 7.1 的时间段查询接口。

### 8.4 人工调整、执行记录（规划中）

| 方法 | 路径 | 说明 |
|------|------|------|
| PUT | `/api/schedule/{id}/default` | 设置默认（当前生效）方案 |
| PUT | `/api/schedule/items/{id}` | 调课（修改时间段或教室，做冲突检测） |
| POST | `/api/schedule/items/conflict-check` | 冲突检测（教师/班级/教室、容量、类型、禁排、连堂） |
| GET | `/api/schedule/{id}/adjust-logs` | 调课日志 |
| GET | `/api/schedule/runs` | 排课执行记录 |
| GET | `/api/schedule/runs/{id}` | 执行记录明细 |

## 9. 课表视图（规划中）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/schedule/{id}/view` | 按 `dimension=teacher/class/classroom` 查看课表 |
| GET | `/api/me/schedule` | 本人课表（教师返回本人，学生返回本班） |

## 10. 统计报表与空教室（规划中）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/stats/hours-distribution` | 课时分布（按教师/班级/教室） |
| GET | `/api/stats/classroom-utilization` | 教室利用率 |
| GET | `/api/stats/dashboard` | 冲突数、成功率、算法代价 |
| GET | `/api/classrooms/free` | 按时间段查询空教室 |

## 统一定位

- 排课算法输入输出格式见 `backend/app/algorithm/scheduler.py` 顶部 docstring 与 `CourseInput`/`RoomInput`/`SlotInput`/`Lesson` 数据类。
- 响应字段定义以 `backend/app/schemas/` 与 `backend/app/models/` 为准，本文档与之保持一致。