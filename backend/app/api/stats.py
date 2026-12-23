"""统计报表与空教室查询（FR-8 结果评估、FR-9 课表视图辅助）。"""
import json
import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models import (
    Course,
    Teacher,
    Class,
    Classroom,
    College,
    TimeSlot,
    Schedule,
    ScheduleItem,
    ScheduleRunLog,
)
from app.schemas import ClassroomRead

# 统计报表属于教务管理功能，仅管理员可查看全校数据；空教室查询对全部登录用户开放
stats_router = APIRouter(
    prefix="/stats",
    tags=["统计报表"],
    dependencies=[Depends(get_current_user), Depends(require_roles("admin"))],
)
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
    """课时分布：按 teacher / class / classroom / college 统计课时数。

    college 维度按「班级所属学院」汇总，未维护学院的班级计入「未分配学院」。
    """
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
    elif dimension == "college":
        stmt = (
            select(College.id, College.name, func.count(ScheduleItem.id))
            .select_from(ScheduleItem)
            .join(Course, ScheduleItem.course_id == Course.id)
            .join(Class, Course.class_id == Class.id)
            .outerjoin(College, Class.college_id == College.id)
            .where(ScheduleItem.schedule_id == sid)
            .group_by(College.id, College.name)
        )
    else:
        raise HTTPException(status_code=400, detail="dimension 仅支持 teacher/class/classroom/college")

    rows = db.execute(stmt).all()
    return [
        {"id": i or 0, "name": n or "未分配学院", "hours": c} for (i, n, c) in rows
    ]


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
    week: int | None = None,
    db: Session = Depends(get_db),
):
    """空教室查询：返回某时间段（可指定周次）未被占用的教室列表。"""
    sid = _resolve_schedule_id(db, schedule_id)
    rows = db.execute(
        select(ScheduleItem.classroom_id, ScheduleItem.weeks).where(
            ScheduleItem.schedule_id == sid,
            ScheduleItem.timeslot_id == timeslot_id,
        )
    ).all()
    occupied = {
        room_id for room_id, weeks in rows if _active_in_week(weeks, week)
    }
    return [r for r in db.scalars(select(Classroom)).all() if r.id not in occupied]


def _week_numbers(raw: str | None) -> set[int] | None:
    """解析 weeks 文本（如 "1-13,15-17"、"7-9单"）为周次集合；空表示每周都有。"""
    text = (raw or "").strip()
    if not text:
        return None
    weeks: set[int] = set()
    for part in text.replace("，", ",").split(","):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?(单|双)?", part.strip())
        if m is None:
            continue
        start = int(m.group(1))
        end = int(m.group(2)) if m.group(2) else start
        parity = m.group(3)
        for w in range(start, end + 1):
            if parity == "单" and w % 2 == 0:
                continue
            if parity == "双" and w % 2 == 1:
                continue
            weeks.add(w)
    return weeks or None


def _active_in_week(raw: str | None, week: int | None) -> bool:
    """该条目在指定周次是否上课（未指定周次时视为都上）。"""
    if week is None:
        return True
    numbers = _week_numbers(raw)
    return numbers is None or week in numbers
