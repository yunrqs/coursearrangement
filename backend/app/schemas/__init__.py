"""Pydantic 数据模型（请求/响应），供接口层使用。"""
from app.schemas.entity import (
    TeacherCreate,
    TeacherRead,
    TeacherUpdate,
    ClassCreate,
    ClassRead,
    ClassUpdate,
    ClassroomCreate,
    ClassroomRead,
    ClassroomUpdate,
    CourseCreate,
    CourseRead,
    CourseUpdate,
)
from app.schemas.schedule import ScheduleGenerateRequest, ScheduleItemRead, ScheduleRead

__all__ = [
    "TeacherCreate", "TeacherRead", "TeacherUpdate",
    "ClassCreate", "ClassRead", "ClassUpdate",
    "ClassroomCreate", "ClassroomRead", "ClassroomUpdate",
    "CourseCreate", "CourseRead", "CourseUpdate",
    "ScheduleGenerateRequest", "ScheduleItemRead", "ScheduleRead",
]