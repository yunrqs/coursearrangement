"""初始化数据库：建表 + 插入示例数据。

用法（在 backend 目录下）：
    python seed.py

前提：MySQL 已建好名为 scheduling 的库，且 .env 中 DATABASE_URL 配置正确。

说明：本脚本覆盖「阶段 0」的全部实体 —— 组织架构、RBAC、基础资源、时间段。
      密码使用 pbkdf2_sha256 散列（与认证模块保持一致）。
"""
from app.core.database import Base, engine, SessionLocal
from app.core.security import hash_password
from app.models import (
    User,
    Teacher, Class, Classroom, Course, TimeSlot,
    Campus, College, Stage, Grade,
    SysRole, SysPermission, SysMenu,
    SysUserRole, SysRoleMenu, SysRolePermission,
)


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("已建表")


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

        # ---------- 系统用户（四个内置角色各一个测试账号，密码均为 123456） ----------
        user_admin = User(username="admin", password_hash=hash_password("123456"), role="admin", real_name="系统管理员")
        user_reg = User(username="registrar", password_hash=hash_password("123456"), role="registrar", real_name="教务老师")
        user_teacher = User(username="teacher01", password_hash=hash_password("123456"), role="teacher", real_name="张伟")
        user_student = User(username="student01", password_hash=hash_password("123456"), role="student", real_name="李同学")
        db.add_all([user_admin, user_reg, user_teacher, user_student])
        db.flush()

        # ---------- RBAC 角色 ----------
        role_admin = SysRole(code="admin", name="管理员", data_scope=1, sort_no=1)
        role_reg = SysRole(code="registrar", name="教务", data_scope=2, sort_no=2)
        role_teacher = SysRole(code="teacher", name="教师", data_scope=3, sort_no=3)
        role_student = SysRole(code="student", name="学生", data_scope=3, sort_no=4)
        db.add_all([role_admin, role_reg, role_teacher, role_student])
        db.flush()

        # 用户—角色
        db.add_all([
            SysUserRole(user_id=user_admin.id, role_id=role_admin.id),
            SysUserRole(user_id=user_reg.id, role_id=role_reg.id),
            SysUserRole(user_id=user_teacher.id, role_id=role_teacher.id),
            SysUserRole(user_id=user_student.id, role_id=role_student.id),
        ])

        # ---------- 菜单（顶层 + 系统管理子菜单） ----------
        menu_system = SysMenu(code="system", name="系统管理", type="menu", route_path="/system", icon="Setting", sort_no=1)
        db.add(menu_system)
        db.flush()
        menus = [
            menu_system,
            SysMenu(code="system-user", parent_id=menu_system.id, name="用户管理", route_path="/system/user", sort_no=1),
            SysMenu(code="system-role", parent_id=menu_system.id, name="角色权限", route_path="/system/role", sort_no=2),
            SysMenu(code="org", name="组织架构", route_path="/organization", icon="OfficeBuilding", sort_no=2),
            SysMenu(code="base", name="基础数据", route_path="/base", icon="DataBoard", sort_no=3),
            SysMenu(code="course-plan", name="课程计划", route_path="/course-plan", icon="Document", sort_no=4),
            SysMenu(code="schedule", name="排课管理", route_path="/schedule", icon="Calendar", sort_no=5),
            SysMenu(code="stats", name="统计报表", route_path="/stats", icon="TrendCharts", sort_no=6),
        ]
        db.add_all(menus)

        # ---------- 权限点 ----------
        permissions = [
            SysPermission(code="system:user:list", name="用户查询", type="api", resource_path="/api/users", http_method="GET"),
            SysPermission(code="system:user:write", name="用户维护", type="api", resource_path="/api/users", http_method="POST"),
            SysPermission(code="course:manage", name="课程计划维护", type="api", resource_path="/api/courses", http_method="POST"),
            SysPermission(code="schedule:generate", name="触发排课", type="api", resource_path="/api/schedule/generate", http_method="POST"),
        ]
        db.add_all(permissions)
        db.flush()

        # 管理员默认拥有全部菜单与权限（其余角色细粒度授权在阶段 1 细化）
        db.add_all([SysRoleMenu(role_id=role_admin.id, menu_id=m.id) for m in menus])
        db.add_all([SysRolePermission(role_id=role_admin.id, permission_id=p.id) for p in permissions])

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
