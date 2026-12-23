"""ORM 模型集中导出，便于其他模块统一导入。"""
from app.models.user import User
from app.models.entity import Teacher, Class, Classroom
from app.models.course import Course, StudentEnrollment
from app.models.timeslot import TimeSlot
from app.models.schedule import Schedule, ScheduleItem, ScheduleRunLog, ScheduleAdjustLog
from app.models.organization import Campus, College, Stage, Grade
from app.models.config import SystemConfig
from app.models.rbac import (
    SysRole,
    SysPermission,
    SysMenu,
    SysUserRole,
    SysRoleMenu,
    SysRolePermission,
)

__all__ = [
    "User",
    "Teacher",
    "Class",
    "Classroom",
    "Course",
    "StudentEnrollment",
    "TimeSlot",
    "Schedule",
    "ScheduleItem",
    "ScheduleRunLog",
    "ScheduleAdjustLog",
    "Campus",
    "College",
    "Stage",
    "Grade",
    "SystemConfig",
    "SysRole",
    "SysPermission",
    "SysMenu",
    "SysUserRole",
    "SysRoleMenu",
    "SysRolePermission",
]
