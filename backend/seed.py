"""初始化数据库：建表 + 插入示例数据。

用法（在 backend 目录下）：
    python seed.py

前提：MySQL 已建好名为 scheduling 的库，且 .env 中 DATABASE_URL 配置正确。

说明：本脚本覆盖「阶段 0」的全部实体 —— 组织架构、RBAC、基础资源、时间段。
      密码使用 pbkdf2_sha256 散列（与认证模块保持一致）。
"""
from sqlalchemy import delete, select

from app.core.database import Base, engine, SessionLocal
from app.core.security import hash_password
from app.models import (
    User,
    Teacher, Class, Classroom, Course, TimeSlot,
    Campus, College, Stage, Grade,
    SysRole, SysPermission, SysMenu,
    SysUserRole, SysRoleMenu, SysRolePermission,
)

# 功能点定义：与接口上的 require_permission 编码一一对应
PERMISSION_DEFS = [
    ("system:user:manage", "用户管理", "/api/users", "*"),
    ("system:rbac:manage", "角色权限菜单管理", "/api/roles", "*"),
    ("org:manage", "组织架构维护", "/api/campuses", "*"),
    ("base:teacher:manage", "教师维护", "/api/teachers", "*"),
    ("base:class:manage", "班级维护", "/api/classes", "*"),
    ("base:classroom:manage", "教室维护", "/api/classrooms", "*"),
    ("course:manage", "课程计划维护", "/api/courses", "*"),
    ("config:manage", "系统配置维护", "/api/config", "PUT"),
    ("schedule:generate", "触发自动排课", "/api/schedule/generate", "POST"),
    ("schedule:adjust", "人工调课", "/api/schedule/items", "PUT"),
    ("schedule:manage", "方案版本管理", "/api/schedule", "DELETE"),
    ("stats:view", "统计报表查看", "/api/stats", "GET"),
]

# 角色可见菜单（None 表示全部，但管理员不含个人课表）
ROLE_MENUS = {
    "admin": None,
    "teacher": {"my-schedule"},
    "student": {"my-class"},
}
ROLE_PERMISSIONS = {
    "admin": "*",
    "teacher": set(),
    "student": set(),
}


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("已建表")


def ensure_rbac(db) -> dict[str, SysRole]:
    """幂等补齐三类角色、功能点、角色-菜单与角色-功能点关系。

    可单独执行（已有库同步权限配置）：
        python -c "from app.core.database import SessionLocal; from seed import ensure_rbac; \
                   db=SessionLocal(); ensure_rbac(db); db.commit()"
    """
    roles: dict[str, SysRole] = {}
    for code, name, scope, sort_no in (
        ("admin", "管理员", 1, 1),
        ("teacher", "教师", 3, 2),
        ("student", "学生", 3, 3),
    ):
        role = db.scalar(select(SysRole).where(SysRole.code == code))
        if role is None:
            role = SysRole(code=code, name=name, data_scope=scope, sort_no=sort_no)
            db.add(role)
            db.flush()
        roles[code] = role

    perms: dict[str, SysPermission] = {}
    for code, name, path, method in PERMISSION_DEFS:
        perm = db.scalar(select(SysPermission).where(SysPermission.code == code))
        if perm is None:
            perm = SysPermission(code=code, name=name, type="api",
                                 resource_path=path, http_method=method, status=1)
            db.add(perm)
            db.flush()
        perms[code] = perm

    menus = {m.code: m for m in db.scalars(select(SysMenu)).all()}
    admin_menu_codes = {c for c in menus if c not in ("my-schedule", "my-class")}

    for role_code, menu_codes in ROLE_MENUS.items():
        role = roles[role_code]
        codes = admin_menu_codes if menu_codes is None else menu_codes

        db.execute(delete(SysRoleMenu).where(SysRoleMenu.role_id == role.id))
        for c in codes:
            menu = menus.get(c)
            if menu is not None:
                db.add(SysRoleMenu(role_id=role.id, menu_id=menu.id))

        db.execute(delete(SysRolePermission).where(SysRolePermission.role_id == role.id))
        perm_codes = list(perms) if ROLE_PERMISSIONS[role_code] == "*" else ROLE_PERMISSIONS[role_code]
        for pc in perm_codes:
            perm = perms.get(pc)
            if perm is not None:
                db.add(SysRolePermission(role_id=role.id, permission_id=perm.id))

    db.flush()
    return roles


def seed():
    db = SessionLocal()
    try:
        # ---------- 组织架构 ----------
        campus = Campus(code="CAMPUS-MAIN", name="主校区", address="学府路 1 号", sort_no=1)
        db.add(campus)
        db.flush()

        college_cs = College(code="CS", name="计算机学院", campus_id=campus.id, sort_no=1)
        college_se = College(code="SE", name="软件学院", campus_id=campus.id, sort_no=2)
        db.add_all([college_cs, college_se])

        stage = Stage(code="STAGE-UNIV", name="大学", level=4)
        db.add(stage)
        db.flush()

        grade = Grade(code="G2023", name="2023 级", stage_id=stage.id, campus_id=campus.id, entry_year=2023)
        db.add(grade)
        db.flush()

        # ---------- 系统用户（三类身份各一个测试账号，密码均为 123456） ----------
        user_admin = User(username="admin", password_hash=hash_password("123456"), role="admin", real_name="系统管理员")
        user_teacher = User(username="teacher01", password_hash=hash_password("123456"), role="teacher", real_name="张伟")
        user_student = User(username="student01", password_hash=hash_password("123456"), role="student", real_name="李同学")
        db.add_all([user_admin, user_teacher, user_student])
        db.flush()

        # ---------- 菜单树（目录 + 叶子菜单，component_path 驱动前端动态路由） ----------
        menus = [
            SysMenu(code="stats", name="统计报表", type="menu", route_path="/stats",
                    component_path="stats/index", icon="TrendCharts", sort_no=1),
            SysMenu(code="user-admin", name="用户管理", type="menu", route_path="/system/user",
                    component_path="system/user/index", icon="User", sort_no=2),
            SysMenu(code="org", name="组织架构", type="menu", route_path="/org", icon="OfficeBuilding", sort_no=3),
            SysMenu(code="course-plan", name="课程计划", type="menu", route_path="/course-plan",
                    component_path="course-plan/index", icon="Calendar", sort_no=4),
            SysMenu(code="schedule", name="排课管理", type="menu", route_path="/schedule", icon="Timer", sort_no=5),
            SysMenu(code="my-schedule", name="我的课表", type="menu", route_path="/my/schedule",
                    component_path="my/schedule", icon="User", sort_no=8),
            SysMenu(code="my-class", name="本班课表", type="menu", route_path="/my/class-schedule",
                    component_path="my/class-schedule", icon="Reading", sort_no=9),
        ]
        db.add_all(menus)
        db.flush()

        def _mid(code):
            return next(m.id for m in menus if m.code == code)

        submenus = [
            # 组织架构（校区/学段不在前端开放维护）
            SysMenu(code="org-college", parent_id=_mid("org"), name="学院管理", type="menu",
                    route_path="/org/college", component_path="org/college", icon="OfficeBuilding", sort_no=1),
            SysMenu(code="org-grade", parent_id=_mid("org"), name="年级管理", type="menu",
                    route_path="/org/grade", component_path="org/grade", icon="Collection", sort_no=4),
            SysMenu(code="org-class", parent_id=_mid("org"), name="行政班管理", type="menu",
                    route_path="/org/class", component_path="org/class", icon="Grid", sort_no=5),
            # 基础数据并入组织架构
            SysMenu(code="base-teacher", parent_id=_mid("org"), name="教师管理", type="menu",
                    route_path="/base/teacher", component_path="base/teacher", icon="Avatar", sort_no=6),
            SysMenu(code="base-class", parent_id=_mid("org"), name="班级管理", type="menu",
                    route_path="/base/class", component_path="org/class", icon="Grid", sort_no=7),
            SysMenu(code="base-classroom", parent_id=_mid("org"), name="教室管理", type="menu",
                    route_path="/base/classroom", component_path="base/classroom", icon="House", sort_no=8),
            # 排课管理
            SysMenu(code="schedule-generate", parent_id=_mid("schedule"), name="排课触发", type="menu",
                    route_path="/schedule/generate", component_path="schedule/generate", icon="MagicStick", sort_no=1),
            SysMenu(code="schedule-timetable", parent_id=_mid("schedule"), name="课表可视化", type="menu",
                    route_path="/schedule/timetable", component_path="schedule/timetable", icon="Grid", sort_no=2),
            SysMenu(code="schedule-version", parent_id=_mid("schedule"), name="方案版本", type="menu",
                    route_path="/schedule/version", component_path="schedule/version", icon="Files", sort_no=3),
            SysMenu(code="schedule-runs", parent_id=_mid("schedule"), name="执行记录", type="menu",
                    route_path="/schedule/runs", component_path="schedule/runs", icon="Document", sort_no=4),
        ]
        db.add_all(submenus)
        db.flush()
        menus += submenus

        # ---------- 角色 / 功能点 / 角色授权（幂等） ----------
        roles = ensure_rbac(db)

        # 用户—角色（测试账号）
        db.add_all([
            SysUserRole(user_id=user_admin.id, role_id=roles["admin"].id),
            SysUserRole(user_id=user_teacher.id, role_id=roles["teacher"].id),
            SysUserRole(user_id=user_student.id, role_id=roles["student"].id),
        ])

        # ---------- 教师 / 班级 / 教室 / 课程 ----------
        teachers = [
            Teacher(name="张伟", code="T001", title="教授", user_id=user_teacher.id,
                    max_day_hours=6, max_week_hours=20, college_id=college_cs.id),
            Teacher(name="李娜", code="T002", title="副教授", college_id=college_cs.id),
            Teacher(name="王强", code="T003", title="讲师", college_id=college_se.id),
        ]
        db.add_all(teachers)
        db.flush()

        classes = [
            Class(name="软件工程2023级1班", code="SE2023-1", student_count=40,
                  campus_id=campus.id, college_id=college_se.id, stage_id=stage.id, grade_id=grade.id),
            Class(name="软件工程2023级2班", code="SE2023-2", student_count=38,
                  campus_id=campus.id, college_id=college_se.id, stage_id=stage.id, grade_id=grade.id),
            Class(name="计算机科学2023级1班", code="CS2023-1", student_count=45,
                  campus_id=campus.id, college_id=college_cs.id, stage_id=stage.id, grade_id=grade.id),
        ]
        db.add_all(classes)
        db.flush()

        # 学生账号归属班级（用于「本班课表」）
        user_student.class_id = classes[0].id

        classrooms = [
            Classroom(name="教学楼A-101", code="A101", capacity=60, room_type="普通", building="教学楼A", floor_no="1", campus_id=campus.id),
            Classroom(name="教学楼A-102", code="A102", capacity=60, room_type="普通", building="教学楼A", floor_no="1", campus_id=campus.id),
            Classroom(name="实验楼B-201", code="B201", capacity=50, room_type="机房", building="实验楼B", floor_no="2", campus_id=campus.id),
            Classroom(name="实验楼B-202", code="B202", capacity=50, room_type="机房", building="实验楼B", floor_no="2", campus_id=campus.id),
        ]
        db.add_all(classrooms)
        db.flush()

        courses = [
            Course(name="数据结构", code="C001", teacher_id=teachers[0].id, class_id=classes[0].id,
                   weekly_hours=4, term="2025-2026-1", priority_level=5),
            Course(name="数据库原理", code="C002", teacher_id=teachers[1].id, class_id=classes[0].id,
                   weekly_hours=4, term="2025-2026-1"),
            Course(name="操作系统", code="C003", teacher_id=teachers[2].id, class_id=classes[1].id,
                   weekly_hours=4, term="2025-2026-1"),
            Course(name="程序设计基础", code="C004", teacher_id=teachers[0].id, class_id=classes[2].id,
                   weekly_hours=2, need_room_type="机房", term="2025-2026-1"),
        ]
        db.add_all(courses)

        # ---------- 时间段：周一~周五，每天 4 大节 ----------
        timeslots = []
        for day in range(1, 6):  # 周一 ~ 周五
            for start in range(1, 8, 2):  # 1, 3, 5, 7
                timeslots.append(TimeSlot(day_of_week=day, start_period=start, end_period=start + 1))
        db.add_all(timeslots)

        db.commit()
        print("示例数据已插入")
    finally:
        db.close()


if __name__ == "__main__":
    create_tables()
    seed()
