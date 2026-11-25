# 排课系统 前端接口契约（REST）

> 后端按本文档实现，前端 `src/api/*.js` 已按此契约对接，**后端接口请勿更改**。
> 联调时关闭前端 mock（`.env.development` 中 `VITE_USE_MOCK=false`），Vite 将 `/api` 代理到后端。

## 通用约定

- 统一前缀：`/api`
- 请求/响应体均为 `application/json`（文件上传用 `multipart/form-data`，下载返回二进制）
- 鉴权：`Authorization: Bearer <token>`（JWT）；除 `POST /auth/login` 外均需携带
- 统一响应包裹：

```json
{ "code": 0, "message": "ok", "data": {} }
```

  - `code === 0` 成功；`code === 401` 未登录/凭证失效；其它为业务错误（`message` 为提示）
- 分页列表：`data` 为 `{ "list": [], "total": 0 }`
- 分页参数：`page`（从 1 开始）、`size`；可选筛选参数按接口说明

## 1. 认证（Auth）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/auth/login` | 登录，body `{ username, password }` |
| POST | `/auth/logout` | 登出 |
| GET | `/auth/me` | 当前用户 + 角色 + 权限 + 菜单 |
| PUT | `/auth/password` | 修改密码，body `{ oldPassword, newPassword }` |

`POST /auth/login` 返回 `data`：

```json
{
  "token": "jwt...",
  "user": { "id": 1, "username": "admin", "name": "管理员" },
  "roles": [{ "id": 1, "code": "admin", "name": "管理员" }],
  "permissions": ["user:list", "user:add", "..."],
  "menus": [
    {
      "id": 1, "parentId": 0, "name": "系统管理", "path": "/system",
      "component": null, "icon": "Setting", "type": 1, "sort": 2,
      "permission": "", "visible": true,
      "children": [
        { "id": 2, "name": "用户管理", "path": "/system/user",
          "component": "system/user/index", "icon": "User", "type": 2, "permission": "user:list" }
      ]
    }
  ]
}
```

菜单 `type`：`1` 目录、`2` 菜单、`3` 按钮/权限；`component` 为前端视图相对 `src/views/` 的路径（目录为 `null`）。

## 2. RBAC（FR-1）

### 用户
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/users?page&size&keyword&status` | 分页列表 |
| POST | `/users` | 新增 |
| PUT | `/users/{id}` | 编辑 |
| DELETE | `/users/{id}` | 删除 |
| PUT | `/users/{id}/status` | 启用/禁用，body `{ status }` |
| PUT | `/users/{id}/password` | 重置密码，body `{ password }` |
| PUT | `/users/{id}/roles` | 分配角色，body `{ roleIds: [] }` |

### 角色
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/roles` | 列表（含内置与自定义） |
| POST | `/roles` | 新增 |
| PUT | `/roles/{id}` | 编辑 |
| DELETE | `/roles/{id}` | 删除 |
| PUT | `/roles/{id}/permissions` | 分配权限+菜单，body `{ permissionIds, menuIds }` |

### 权限
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/permissions` | 权限树 |
| POST | `/permissions` | 新增 |
| PUT | `/permissions/{id}` | 编辑 |
| DELETE | `/permissions/{id}` | 删除 |

### 菜单
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/menus` | 菜单树 |
| POST | `/menus` | 新增 |
| PUT | `/menus/{id}` | 编辑 |
| DELETE | `/menus/{id}` | 删除 |

## 3. 组织架构（FR-2）

均为标准 CRUD，`GET` 支持分页或全量（前端传 `all=1` 取全量做下拉）。

| 资源 | 路径 | 关键字段 |
| --- | --- | --- |
| 校区 | `/campuses` | `name` |
| 学院 | `/colleges` | `name`, `campusId` |
| 学段 | `/stages` | `name` |
| 年级 | `/grades` | `name`, `stageId` |
| 行政班 | `/classes` | `name`, `code`, `headcount`, `campusId`, `collegeId`, `gradeId`, `forbiddenSlots` |

`forbiddenSlots`：班级禁排时间，数组 `[{ "weekday": 1, "periods": [1,2] }]`。

## 4. 基础数据（FR-4/5/6）

| 资源 | 路径 | 关键字段 |
| --- | --- | --- |
| 教师 | `/teachers` | `name`, `code`(工号), `title`(职称), `userId`, `dailyLimit`, `weeklyLimit`, `forbiddenSlots`, `preferences` |
| 教室 | `/classrooms` | `name`, `code`, `capacity`, `type`(普通/机房/实验室/体育馆), `campusId`, `collegeId`, `buildingId` |
| 教学楼 | `/buildings` | `name`, `campusId` |
| 课程 | `/courses` | `code`, `name`, `type`(所需教室类型), `weeklyHours` |

## 5. 课程计划（FR-3）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/course-plans?semester&classId&teacherId&courseId&page&size` | 多条件筛选 |
| POST | `/course-plans` | 新增任务 |
| PUT | `/course-plans/{id}` | 编辑 |
| DELETE | `/course-plans/{id}` | 删除（若被排课结果引用返回错误提示） |
| GET | `/course-plans/template` | 下载 Excel 模板（二进制） |
| POST | `/course-plans/import` | 上传 Excel 导入（multipart，字段名 `file`） |
| GET | `/course-plans/export` | 导出 Excel（二进制，支持同样筛选参数） |

课程计划字段：`semester`(学期), `courseId`, `teacherId`, `classId`, `weeklyHours`, `priority`, `needContinuous`(连堂), `fixedSlots`(固定时间 `[{weekday,periods}]`), `forbiddenSlots`(禁排), `remark`。

## 6. 时间段与配置（FR-7）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/timeslots` | 时间段列表（含 `weekday`, `startPeriod`, `endPeriod`, `isTeaching`, `isRest`） |
| POST | `/timeslots/batch` | 批量保存时间片模板 |
| GET | `/config` | 读取排课规则与功能开关 |
| PUT | `/config` | 保存配置 |

配置结构：

```json
{
  "rules": { "weekendEnabled": false, "maxContinuous": 2, "defaultDailyLimit": 4, "defaultWeeklyLimit": 20 },
  "switches": { "continuousEnabled": true, "forbiddenEnabled": true, "priorityEnabled": true }
}
```

## 7. 排课（FR-8/9/10/11）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/schedule/generate` | 触发排课，body `{ name, semester }` |
| GET | `/schedule/plans` | 方案列表 |
| GET | `/schedule/plans/{id}` | 方案详情 |
| DELETE | `/schedule/plans/{id}` | 删除方案 |
| PUT | `/schedule/plans/{id}/default` | 设为默认方案 |
| GET | `/schedule/plans/{id}/items?dimension=class\|teacher\|classroom&dimensionId=&weekday=` | 课表条目 |
| GET | `/schedule/plans/{id}/summary` | 结果摘要 |
| PUT | `/schedule/items/{id}` | 人工调整，body `{ timeSlotId, classroomId, force }` |
| GET | `/schedule/runs?page&size` | 执行记录 |
| GET | `/schedule/runs/{id}` | 执行明细 |
| GET | `/schedule/adjust-logs?planId&page&size` | 调课日志 |

`POST /schedule/generate` 返回 `data`：

```json
{
  "planId": 1,
  "summary": {
    "total": 120, "success": 110, "unassigned": 7, "conflict": 3,
    "successRate": 0.917,
    "unassignedReasons": [{ "reason": "教师禁排", "count": 4 }, { "reason": "无可用教室", "count": 3 }],
    "cost": 12.5, "duration": 3.2
  }
}
```

课表条目 `items` 返回 `data`（前端据此展开网格）：

```json
{
  "weekdays": [1,2,3,4,5],
  "periods": [1,2,3,4,5,6,7,8],
  "list": [
    { "id": 1, "coursePlanId": 10, "courseName": "数学", "teacherName": "张三",
      "className": "高一(1)班", "classroomName": "A101", "weekday": 1,
      "startPeriod": 1, "endPeriod": 2, "conflict": false }
  ]
}
```

`PUT /schedule/items/{id}` 返回 `data`（冲突实时检测）：

```json
{ "conflict": true, "conflicts": [{ "code": "H1", "message": "教师张三该时段已有课" }], "item": { } }
```

## 8. 统计与空教室（FR-12）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/stats/overview` | 仪表盘汇总（成功率、冲突数、算法代价、课时分布） |
| GET | `/stats/hour-distribution?dimension=teacher\|class\|classroom` | 课时分布 |
| GET | `/stats/classroom-utilization` | 教室利用率 |
| GET | `/classrooms/empty?weekday&startPeriod&endPeriod` | 空教室查询 |

## 9. 我的课表（场景四/六）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/schedule/my` | 教师本人课表（按当前登录教师过滤） |
| GET | `/schedule/my-class` | 学生本班课表（按学生所属班级过滤） |

两接口返回与 `GET /schedule/plans/{id}/items` 相同的网格结构。
