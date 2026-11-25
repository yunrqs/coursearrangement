"""排课相关路由：触发模拟退火算法、查询课表。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import Course, Class, Classroom, TimeSlot, Schedule, ScheduleItem
from app.schemas import ScheduleGenerateRequest, ScheduleRead
from app.algorithm.scheduler import (
    SimulatedAnnealingScheduler,
    CourseInput,
    RoomInput,
    SlotInput,
)

router = APIRouter(prefix="/schedule", tags=["排课"], dependencies=[Depends(get_current_user)])


@router.post("/generate", response_model=ScheduleRead)
def generate_schedule(payload: ScheduleGenerateRequest, db: Session = Depends(get_db)):
    """读取库中的课程/教室/时间段，运行模拟退火，保存排课方案。"""
    courses = db.scalars(select(Course)).all()
    classrooms = db.scalars(select(Classroom)).all()
    timeslots = db.scalars(select(TimeSlot)).all()

    if not courses or not classrooms or not timeslots:
        raise HTTPException(status_code=400, detail="课程、教室或时间段数据为空，无法排课")

    # 班级人数映射（用于教室容量约束）
    class_count = {c.id: c.student_count for c in db.scalars(select(Class)).all()}

    alg_courses = [
        CourseInput(
            course_id=c.id,
            teacher_id=c.teacher_id,
            class_id=c.class_id,
            student_count=class_count.get(c.class_id, 0),
            weekly_hours=c.weekly_hours,
            need_room_type=c.need_room_type,
        )
        for c in courses
    ]
    alg_rooms = [RoomInput(r.id, r.capacity, r.room_type) for r in classrooms]
    alg_slots = [SlotInput(s.id, s.day_of_week, s.start_period, s.end_period) for s in timeslots]

    scheduler = SimulatedAnnealingScheduler(alg_courses, alg_rooms, alg_slots)
    lessons = scheduler.run()

    # 保存排课方案
    schedule = Schedule(name=payload.name, version=1, is_default=False)
    db.add(schedule)
    db.flush()  # 取得 schedule.id

    for lesson in lessons:
        db.add(
            ScheduleItem(
                schedule_id=schedule.id,
                course_id=lesson.course_id,
                timeslot_id=lesson.slot_id,
                classroom_id=lesson.room_id,
            )
        )
    db.commit()
    db.refresh(schedule)
    return schedule


@router.get("", response_model=list[ScheduleRead])
def list_schedules(db: Session = Depends(get_db)):
    return db.scalars(select(Schedule)).all()