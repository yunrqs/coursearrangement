"""清空所有业务数据，仅保留管理员账号与 RBAC（角色/权限/菜单）。

用法（在 backend 目录下）：
    .venv/Scripts/python.exe scripts/clear_data.py          # 交互确认
    .venv/Scripts/python.exe scripts/clear_data.py --yes    # 直接执行

清空内容：排课方案/条目/执行记录/调课日志、选课记录、课程、时间段、教室、教师、
非管理员用户（及其角色关联）、班级、校区、学院、学段、年级。
保留内容：admin 账号及角色关联、sys_roles / sys_permissions / sys_menus 及关联表、system_configs。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import delete, func, select

from app.core.database import SessionLocal
from app.models import (
    User,
    Teacher,
    Class,
    Classroom,
    Course,
    TimeSlot,
    Campus,
    College,
    Stage,
    Grade,
    Schedule,
    ScheduleItem,
    ScheduleRunLog,
    ScheduleAdjustLog,
    StudentEnrollment,
    SysUserRole,
)


def clear_business_data() -> None:
    db = SessionLocal()
    try:
        # 1. 排课/选课（引用课程、用户、方案、时间段、教室）
        db.execute(delete(ScheduleAdjustLog))
        db.execute(delete(ScheduleRunLog))
        db.execute(delete(ScheduleItem))
        db.execute(delete(StudentEnrollment))
        # 2. 课程与排课方案
        db.execute(delete(Course))
        db.execute(delete(Schedule))
        # 3. 基础资源
        db.execute(delete(TimeSlot))
        db.execute(delete(Classroom))
        db.execute(delete(Teacher))
        # 4. 非管理员用户及其角色关联
        non_admin = db.scalars(select(User.id).where(User.role != "admin")).all()
        if non_admin:
            db.execute(delete(SysUserRole).where(SysUserRole.user_id.in_(non_admin)))
            db.execute(delete(User).where(User.id.in_(non_admin)))
        # 5. 班级与组织架构
        db.execute(delete(Class))
        db.execute(delete(College))
        db.execute(delete(Grade))
        db.execute(delete(Stage))
        db.execute(delete(Campus))
        db.commit()

        users = db.execute(select(User.username, User.role)).all()
        print("清空完成，剩余用户:", [(u[0], u[1]) for u in users])
        for model in (
            Course, Teacher, Class, Classroom, TimeSlot, Campus, College, Stage, Grade,
            Schedule, ScheduleItem, StudentEnrollment,
        ):
            count = db.scalar(select(func.count()).select_from(model))
            print(f"  {model.__tablename__}: {count} 行")
    finally:
        db.close()


if __name__ == "__main__":
    if "--yes" not in sys.argv:
        answer = input("将清空所有业务数据（仅保留管理员与 RBAC），确认执行？(y/N) ").strip().lower()
        if answer not in ("y", "yes"):
            print("已取消")
            sys.exit(0)
    clear_business_data()
