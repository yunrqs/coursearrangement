"""统计报表与空教室查询（FR-8 结果评估、FR-9 课表视图辅助）。"""
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import (
    Course,
    Teacher,
    Class,
    Classroom,
    TimeSlot,
    Schedule,
    ScheduleItem,
    ScheduleRunLog,
)
from app.schemas import ClassroomRead

stats_router = APIRouter(prefix="/stats", tags=["统计报表"], dependencies=[Depends(get_current_user)])
free_router = APIRouter(prefix="/classrooms", tags=["空教室"], dependencies=[Depends(get_current_user)])


def _resolve_schedule_id(db: Session, schedule_id: int | None) -> int:
    """解析方案 id：缺省时取默认方案。"""
    if schedule_id is not None:
        if db.get(Schedule, schedule_id) is None:
            raise HTTPException(status_code=404, detail="排课方案不存在")
        return schedule_id
    default = db.scalar(
        select(Schedule)
        .where(Schedule.is_default.is_(True))
        .order_by(Schedule.created_at.desc())
    )
    if default is None:
        raise HTTPException(status_code=404, detail="暂无默认排课方案")
    return default.id


@stats_router.get("/hours-distribution")
def hours_distribution(
    dimension: str = "teacher",
    schedule_id: int | None = None,
    db: Session = Depends(get_db),
):
    """课时分布：按 teacher / class / classroom 统计课时数。"""
    sid = _resolve_schedule_id(db, schedule_id)

    if dimension == "teacher":
        stmt = (
            select(Teacher.id, Teacher.name, func.count(ScheduleItem.id))
            .join(Course, ScheduleItem.course_id == Course.id)
            .join(Teacher, Course.teacher_id == Teacher.id)
            .where(ScheduleItem.schedule_id == sid)
            .group_by(Teacher.id, Teacher.name)
        )
    elif dimension == "class":
        stmt = (
            select(Class.id, Class.name, func.count(ScheduleItem.id))
            .join(Course, ScheduleItem.course_id == Course.id)
            .join(Class, Course.class_id == Class.id)
            .where(ScheduleItem.schedule_id == sid)
            .group_by(Class.id, Class.name)
        )
    elif dimension == "classroom":
        stmt = (
            select(Classroom.id, Classroom.name, func.count(ScheduleItem.id))
            .join(ScheduleItem, ScheduleItem.classroom_id == Classroom.id)
            .where(ScheduleItem.schedule_id == sid)
            .group_by(Classroom.id, Classroom.name)
        )
    else:
        raise HTTPException(status_code=400, detail="dimension 仅支持 teacher/class/classroom")

    rows = db.execute(stmt).all()
    return [{"id": i, "name": n, "hours": c} for (i, n, c) in rows]


@stats_router.get("/classroom-utilization")
def classroom_utilization(
    schedule_id: int | None = None,
    db: Session = Depends(get_db),
):
    """教室利用率：每个教室被占用课时数 / 总时间段数。"""
    sid = _resolve_schedule_id(db, schedule_id)
    total_slots = len(db.scalars(select(TimeSlot)).all())

    rows = db.execute(
        select(Classroom.id, func.count(ScheduleItem.id))
        .join(ScheduleItem, ScheduleItem.classroom_id == Classroom.id)
        .where(ScheduleItem.schedule_id == sid)
        .group_by(Classroom.id)
    ).all()
    used_map = {cid: cnt for (cid, cnt) in rows}

    result = []
    for r in db.scalars(select(Classroom)).all():
        used = used_map.get(r.id, 0)
        utilization = round(used / total_slots, 4) if total_slots else 0.0
        result.append(
            {
                "classroom_id": r.id,
                "name": r.name,
                "code": r.code,
                "used_slots": used,
                "total_slots": total_slots,
                "utilization": utilization,
            }
        )
    return result


@stats_router.get("/dashboard")
def dashboard(
    schedule_id: int | None = None,
    db: Session = Depends(get_db),
):
    """综合看板：最近一次排课的摘要 + 全局方案/执行记录数。"""
    sid = _resolve_schedule_id(db, schedule_id)

    run_log = db.scalar(
        select(ScheduleRunLog)
        .where(ScheduleRunLog.schedule_id == sid)
        .order_by(ScheduleRunLog.created_at.desc())
    )
    summary = {}
    if run_log is not None:
        try:
            summary = json.loads(run_log.summary)
        except json.JSONDecodeError:
            summary = {}

    total_schedules = len(db.scalars(select(Schedule)).all())
    total_runs = len(db.scalars(select(ScheduleRunLog)).all())

    return {
        "schedule_id": sid,
        "total_tasks": summary.get("total_tasks", 0),
        "scheduled": summary.get("scheduled", 0),
        "conflicts": summary.get("conflicts", 0),
        "unscheduled": summary.get("unscheduled", 0),
        "success_rate": summary.get("success_rate", 0.0),
        "best_cost": summary.get("best_cost", 0.0),
        "total_schedules": total_schedules,
        "total_runs": total_runs,
    }


@free_router.get("/free", response_model=list[ClassroomRead])
def free_classrooms(
    timeslot_id: int,
    schedule_id: int | None = None,
    db: Session = Depends(get_db),
):
    """空教室查询：返回某时间段未被占用的教室列表。"""
    sid = _resolve_schedule_id(db, schedule_id)
    occupied = set(
        db.scalars(
            select(ScheduleItem.classroom_id).where(
                ScheduleItem.schedule_id == sid,
                ScheduleItem.timeslot_id == timeslot_id,
            )
        ).all()
    )
    return [r for r in db.scalars(select(Classroom)).all() if r.id not in occupied]
