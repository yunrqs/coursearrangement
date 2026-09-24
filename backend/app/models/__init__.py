"""ORM 模型集中导出，便于其他模块统一导入。"""
from app.models.user import User
from app.models.entity import Teacher, Class, Classroom
from app.models.course import Course
from app.models.timeslot import TimeSlot
from app.models.schedule import Schedule, ScheduleItem

__all__ = [
    "User",
    "Teacher",
    "Class",
    "Classroom",
    "Course",
    "TimeSlot",
    "Schedule",
    "ScheduleItem",
]