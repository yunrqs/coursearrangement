"""核心资源（教师/班级/教室）的 CRUD 路由定义。

课程计划因需筛选、Excel 导入导出、删除引用校验，走 app/api/courses.py 专用路由。
"""
from fastapi import Depends

from app.api.crud import create_crud_router
from app.core.security import get_current_user
from app.models import Teacher, Class, Classroom
from app.schemas import (
    TeacherCreate, TeacherRead, TeacherUpdate,
    ClassCreate, ClassRead, ClassUpdate,
    ClassroomCreate, ClassroomRead, ClassroomUpdate,
)

_auth = [Depends(get_current_user)]

teacher_router = create_crud_router(Teacher, TeacherRead, TeacherCreate, TeacherUpdate, "/teachers", "教师", dependencies=_auth)
class_router = create_crud_router(Class, ClassRead, ClassCreate, ClassUpdate, "/classes", "班级", dependencies=_auth)
classroom_router = create_crud_router(Classroom, ClassroomRead, ClassroomCreate, ClassroomUpdate, "/classrooms", "教室", dependencies=_auth)
