"""班级学生名单：维护学生与行政班的归属，人数按实际学生数自动统计。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models import Class, User
from app.schemas import ClassStudentAssign

router = APIRouter(prefix="/classes", tags=["班级"], dependencies=[Depends(get_current_user)])

_manage = [Depends(require_permission("base:class:manage"))]


def sync_class_count(db: Session, class_id: int | None) -> None:
    """按班级实际学生数刷新 classes.student_count（不提交事务）。"""
    if class_id is None:
        return
    cls = db.get(Class, class_id)
    if cls is None:
        return
    cls.student_count = db.scalar(
        select(func.count()).select_from(User).where(
            User.class_id == class_id, User.role == "student"
        )
    ) or 0


@router.get("/{class_id}/students", dependencies=_manage)
def list_class_students(class_id: int, db: Session = Depends(get_db)):
    if db.get(Class, class_id) is None:
        raise HTTPException(status_code=404, detail="班级不存在")
    rows = db.scalars(
        select(User)
        .where(User.class_id == class_id, User.role == "student")
        .order_by(User.id)
    ).all()
    return [
        {"id": u.id, "username": u.username, "real_name": u.real_name}
        for u in rows
    ]


@router.put("/{class_id}/students", dependencies=_manage)
def assign_class_students(class_id: int, payload: ClassStudentAssign, db: Session = Depends(get_db)):
    """把选中的学生设为该班成员，未选中的原有成员移出该班。"""
    if db.get(Class, class_id) is None:
        raise HTTPException(status_code=404, detail="班级不存在")

    wanted = set(payload.user_ids)
    for user in db.scalars(
        select(User).where(User.class_id == class_id, User.role == "student")
    ).all():
        if user.id not in wanted:
            user.class_id = None

    if wanted:
        for user in db.scalars(
            select(User).where(User.id.in_(wanted), User.role == "student")
        ).all():
            user.class_id = class_id

    db.flush()
    sync_class_count(db, class_id)
    db.commit()
    return {"class_id": class_id, "student_ids": sorted(wanted)}
