"""核心资源（教师/班级/教室）的 CRUD 路由定义。

课程计划因需筛选、Excel 导入导出、删除引用校验，走 app/api/courses.py 专用路由。
删除主数据时若存在配课/课表/学生等引用，默认拒绝并提示；带 cascade=true 时先清理关联数据。
"""
from fastapi import Depends, HTTPException
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.api.crud import create_crud_router
from app.core.security import get_current_user, require_permission
from app.models import Course, ScheduleItem, Teacher, Class, Classroom, User
from app.schemas import (
    TeacherCreate, TeacherRead, TeacherUpdate,
    ClassCreate, ClassRead, ClassUpdate,
    ClassroomCreate, ClassroomRead, ClassroomUpdate,
)

_auth = [Depends(get_current_user)]


def _course_ids(db: Session, **filters) -> list[int]:
    return db.scalars(select(Course.id).filter_by(**filters)).all()


def _item_count(db: Session, course_ids: list[int]) -> int:
    if not course_ids:
        return 0
    return db.scalar(
        select(func.count()).select_from(ScheduleItem).where(ScheduleItem.course_id.in_(course_ids))
    ) or 0


def _drop_courses(db: Session, course_ids: list[int]) -> None:
    if not course_ids:
        return
    db.execute(delete(ScheduleItem).where(ScheduleItem.course_id.in_(course_ids)))
    db.execute(delete(Course).where(Course.id.in_(course_ids)))


def _teacher_delete_hook(db: Session, teacher: Teacher, cascade: bool) -> None:
    course_ids = _course_ids(db, teacher_id=teacher.id)
    items = _item_count(db, course_ids)
    if not course_ids:
        return
    if not cascade:
        raise HTTPException(
            status_code=400,
            detail=f"教师「{teacher.name}」关联 {len(course_ids)} 门配课、{items} 条课表记录",
        )
    _drop_courses(db, course_ids)


def _class_delete_hook(db: Session, cls: Class, cascade: bool) -> None:
    course_ids = _course_ids(db, class_id=cls.id)
    items = _item_count(db, course_ids)
    students = db.scalar(
        select(func.count()).select_from(User).where(User.class_id == cls.id)
    ) or 0
    if not course_ids and not students:
        return
    if not cascade:
        raise HTTPException(
            status_code=400,
            detail=f"班级「{cls.name}」关联 {len(course_ids)} 门配课、{items} 条课表记录、{students} 名学生",
        )
    _drop_courses(db, course_ids)
    if students:
        db.execute(update(User).where(User.class_id == cls.id).values(class_id=None))


def _classroom_delete_hook(db: Session, room: Classroom, cascade: bool) -> None:
    items = db.scalar(
        select(func.count()).select_from(ScheduleItem).where(ScheduleItem.classroom_id == room.id)
    ) or 0
    if not items:
        return
    if not cascade:
        raise HTTPException(
            status_code=400,
            detail=f"教室「{room.name}」被 {items} 条课表记录占用",
        )
    db.execute(delete(ScheduleItem).where(ScheduleItem.classroom_id == room.id))


teacher_router = create_crud_router(
    Teacher, TeacherRead, TeacherCreate, TeacherUpdate, "/teachers", "教师",
    dependencies=_auth,
    write_dependencies=[Depends(require_permission("base:teacher:manage"))],
    delete_hook=_teacher_delete_hook,
)
class_router = create_crud_router(
    Class, ClassRead, ClassCreate, ClassUpdate, "/classes", "班级",
    dependencies=_auth,
    write_dependencies=[Depends(require_permission("base:class:manage"))],
    delete_hook=_class_delete_hook,
)
classroom_router = create_crud_router(
    Classroom, ClassroomRead, ClassroomCreate, ClassroomUpdate, "/classrooms", "教室",
    dependencies=_auth,
    write_dependencies=[Depends(require_permission("base:classroom:manage"))],
    delete_hook=_classroom_delete_hook,
)
