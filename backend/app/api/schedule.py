"""排课相关路由：触发模拟退火算法、查询课表、方案版本与执行记录。"""
import json
import time
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user, require_permission, require_roles
from app.models import (
    Course,
    Class,
    Teacher,
    Classroom,
    TimeSlot,
    Schedule,
    ScheduleItem,
    StudentEnrollment,
    ScheduleRunLog,
    ScheduleAdjustLog,
    SystemConfig,
    User,
)
from app.schemas import (
    ScheduleGenerateRequest,
    ScheduleGenerateResponse,
    ScheduleRead,
    ScheduleItemRead,
    ScheduleItemDetailRead,
    ScheduleRunLogRead,
    ScheduleItemAdjustRequest,
    ConflictCheckRequest,
    ConflictItem,
    ConflictCheckResponse,
    ScheduleAdjustLogRead,
)
from app.algorithm.scheduler import (
    SimulatedAnnealingScheduler,
    CourseInput,
    RoomInput,
    SlotInput,
)

# 排课与课表版本属于教务功能：全部接口仅管理员可用，教师/学生走 /me/schedule
router = APIRouter(
    prefix="/schedule",
    tags=["排课"],
    dependencies=[Depends(get_current_user), Depends(require_roles("admin"))],
)

DEFAULT_RULES = {
    "allow_weekend": False,
    "max_continuous_size": 2,
    "default_max_day_hours": 6,
    "default_max_week_hours": 20,
}
DEFAULT_SWITCHES = {
    "enable_priority": True,
    "enable_continuous": True,
    "enable_fixed_time": True,
    "enable_teacher_preference": True,
}


def _read_config(db: Session, key: str, default: dict) -> dict:
    row = db.scalar(select(SystemConfig).where(SystemConfig.config_key == key))
    if row is None:
        return dict(default)
    try:
        return json.loads(row.config_value)
    except json.JSONDecodeError:
        return dict(default)


def _parse_slot_ids(raw: str | None) -> set[int]:
    """把禁排时间 JSON 数组字符串解析为 slot_id 集合。"""
    if not raw:
        return set()
    try:
        data = json.loads(raw)
        return {int(x) for x in data}
    except (json.JSONDecodeError, TypeError, ValueError):
        return set()


def _slots_overlap(day1, start1, end1, day2, start2, end2) -> bool:
    """两个时间段是否重叠（同一天且节次区间相交）。"""
    if day1 != day2:
        return False
    return not (end1 <= start2 or end2 <= start1)


def _is_continuous(slots: list[tuple[int, int, int]]) -> bool:
    """判断一组 (day, start, end) 是否同一天且节次连续。"""
    if len(slots) < 2:
        return True
    if len({d for d, _, _ in slots}) != 1:
        return False
    ordered = sorted(slots, key=lambda x: x[1])
    for a, b in zip(ordered, ordered[1:]):
        if b[1] != a[2] + 1:
            return False
    return True


def _check_conflicts(
    db: Session,
    schedule_id: int,
    course: Course,
    timeslot: TimeSlot,
    classroom: Classroom,
    exclude_item_id: int | None = None,
) -> list[ConflictItem]:
    """检测把某课程排到某 (时间段, 教室) 是否与其他条目/自身约束冲突。"""
    conflicts: list[ConflictItem] = []
    cls = db.get(Class, course.class_id)
    teacher = db.get(Teacher, course.teacher_id)

    # H4 教室容量
    if cls and classroom.capacity < cls.student_count:
        conflicts.append(ConflictItem(type="CLASSROOM_CAPACITY", message="教室容量小于班级人数"))
    # H5 教室类型
    if course.need_room_type and classroom.room_type != course.need_room_type:
        conflicts.append(ConflictItem(type="ROOM_TYPE_MISMATCH", message=f"教室类型不匹配（需 {course.need_room_type}）"))
    # 固定教室
    if course.need_fixed_room and course.fixed_room_id and classroom.id != course.fixed_room_id:
        conflicts.append(ConflictItem(type="FIXED_ROOM", message="该课程指定了固定教室"))
    # H6 固定时间
    if course.need_fixed_time:
        if timeslot.day_of_week != course.fixed_weekday:
            conflicts.append(ConflictItem(type="FIXED_TIME", message="不满足固定星期"))
        elif course.fixed_period is not None and not (
            timeslot.start_period <= course.fixed_period <= timeslot.end_period
        ):
            conflicts.append(ConflictItem(type="FIXED_TIME", message="不满足固定节次"))
    # H8 教师禁排
    if teacher and timeslot.id in _parse_slot_ids(teacher.forbidden_time_slots):
        conflicts.append(ConflictItem(type="TEACHER_FORBIDDEN", message="教师禁排时间"))
    # H9 班级禁排
    if cls and timeslot.id in _parse_slot_ids(cls.forbidden_time_slots):
        conflicts.append(ConflictItem(type="CLASS_FORBIDDEN", message="班级禁排时间"))
    # H11 可排时间片
    if not timeslot.is_teaching:
        conflicts.append(ConflictItem(type="NOT_TEACHING_SLOT", message="非教学时间片"))

    # H1/H2/H3 与其他条目冲突
    rows = db.execute(
        select(
            ScheduleItem.id,
            Course.teacher_id,
            Course.class_id,
            ScheduleItem.classroom_id,
            TimeSlot.day_of_week,
            TimeSlot.start_period,
            TimeSlot.end_period,
        )
        .join(Course, ScheduleItem.course_id == Course.id)
        .join(TimeSlot, ScheduleItem.timeslot_id == TimeSlot.id)
        .where(ScheduleItem.schedule_id == schedule_id)
    ).all()
    for (item_id, t_id, c_id, room_id, day, start, end) in rows:
        if exclude_item_id is not None and item_id == exclude_item_id:
            continue
        if not _slots_overlap(
            timeslot.day_of_week, timeslot.start_period, timeslot.end_period,
            day, start, end,
        ):
            continue
        if t_id == course.teacher_id:
            conflicts.append(ConflictItem(type="TEACHER_CONFLICT", message="教师时间冲突"))
        if c_id == course.class_id:
            conflicts.append(ConflictItem(type="CLASS_CONFLICT", message="班级时间冲突"))
        if room_id == classroom.id:
            conflicts.append(ConflictItem(type="CLASSROOM_CONFLICT", message="教室已被占用"))

    # H7 连堂：改后该课程全部条目需同天连续
    if course.need_continuous:
        slot_rows = db.execute(
            select(
                ScheduleItem.id,
                TimeSlot.day_of_week,
                TimeSlot.start_period,
                TimeSlot.end_period,
            )
            .join(TimeSlot, ScheduleItem.timeslot_id == TimeSlot.id)
            .where(
                ScheduleItem.schedule_id == schedule_id,
                ScheduleItem.course_id == course.id,
            )
        ).all()
        slots = [
            (d, s, e) for (iid, d, s, e) in slot_rows if iid != exclude_item_id
        ]
        slots.append((timeslot.day_of_week, timeslot.start_period, timeslot.end_period))
        if not _is_continuous(slots):
            conflicts.append(ConflictItem(type="CONTINUOUS", message="连堂课时未连续/未同一天"))

    return conflicts



@router.post(
    "/generate",
    response_model=ScheduleGenerateResponse,
    dependencies=[Depends(require_permission("schedule:generate"))],
)
def generate_schedule(payload: ScheduleGenerateRequest, db: Session = Depends(get_db)):
    """读取库中课程/教室/时间段及约束，运行模拟退火，保存方案与执行记录。"""
    course_stmt = select(Course)
    if payload.term:
        course_stmt = course_stmt.where(Course.term == payload.term)
    courses = db.scalars(course_stmt).all()
    classrooms = db.scalars(select(Classroom)).all()
    timeslots = db.scalars(select(TimeSlot)).all()

    if not courses or not classrooms or not timeslots:
        raise HTTPException(status_code=400, detail="课程、教室或时间段数据为空，无法排课")

    teacher_map = {t.id: t for t in db.scalars(select(Teacher)).all()}
    class_map = {c.id: c for c in db.scalars(select(Class)).all()}

    rules = _read_config(db, "rules", DEFAULT_RULES)
    switches = _read_config(db, "switches", DEFAULT_SWITCHES)

    alg_courses = []
    for c in courses:
        cls = class_map.get(c.class_id)
        teacher = teacher_map.get(c.teacher_id)
        alg_courses.append(
            CourseInput(
                course_id=c.id,
                teacher_id=c.teacher_id,
                class_id=c.class_id,
                student_count=cls.student_count if cls else 0,
                weekly_hours=c.weekly_hours,
                need_room_type=c.need_room_type,
                priority_level=c.priority_level,
                need_continuous=c.need_continuous,
                continuous_size=c.continuous_size,
                need_fixed_time=c.need_fixed_time,
                fixed_weekday=c.fixed_weekday,
                fixed_period=c.fixed_period,
                need_fixed_room=c.need_fixed_room,
                fixed_room_id=c.fixed_room_id,
                allow_conflict=c.allow_conflict,
                teacher_max_day_hours=teacher.max_day_hours if teacher else None,
                teacher_max_week_hours=teacher.max_week_hours if teacher else None,
                teacher_forbidden_slots=_parse_slot_ids(teacher.forbidden_time_slots if teacher else None),
                class_forbidden_slots=_parse_slot_ids(cls.forbidden_time_slots if cls else None),
                campus_id=cls.campus_id if cls else None,
                college_id=cls.college_id if cls else None,
            )
        )
    alg_rooms = [
        RoomInput(r.id, r.capacity, r.room_type, r.campus_id, r.college_id)
        for r in classrooms
    ]
    alg_slots = [
        SlotInput(s.id, s.day_of_week, s.start_period, s.end_period, s.is_teaching)
        for s in timeslots
    ]

    initial_temp = payload.initial_temp if payload.initial_temp is not None else settings.sa_initial_temp
    cooling_rate = payload.cooling_rate if payload.cooling_rate is not None else settings.sa_cooling_rate
    max_iterations = payload.max_iterations if payload.max_iterations is not None else settings.sa_max_iterations

    scheduler = SimulatedAnnealingScheduler(
        alg_courses,
        alg_rooms,
        alg_slots,
        initial_temp=initial_temp,
        cooling_rate=cooling_rate,
        max_iterations=max_iterations,
        rules=rules,
        switches=switches,
    )

    start = time.perf_counter()
    lessons = scheduler.run()
    duration_ms = int((time.perf_counter() - start) * 1000)
    summary = scheduler.summary()

    # 为每门课补全名称信息，便于前端展示“成功/冲突/未排”明细
    course_map = {c.id: c for c in courses}
    for task in summary.get("tasks", []):
        c = course_map.get(task["course_id"])
        if not c:
            continue
        teacher = teacher_map.get(c.teacher_id)
        cls = class_map.get(c.class_id)
        task["course_name"] = c.name
        task["teacher_name"] = teacher.name if teacher else None
        task["class_name"] = cls.name if cls else None
        task["weekly_hours"] = c.weekly_hours
        task["term"] = c.term

    # 版本号：全局自增
    max_version = db.scalar(select(func.max(Schedule.version))) or 0
    version = max_version + 1
    # 首次生成（无默认方案）时设为默认
    has_default = db.scalar(
        select(Schedule.id).where(Schedule.is_default.is_(True)).limit(1)
    ) is not None

    schedule = Schedule(
        name=payload.name,
        version=version,
        is_default=not has_default,
    )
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

    run_log = ScheduleRunLog(
        batch=f"RUN-{datetime.now():%Y%m%d%H%M%S}-{uuid.uuid4().hex[:6]}",
        schedule_id=schedule.id,
        params=json.dumps(
            {
                "term": payload.term,
                "initial_temp": initial_temp,
                "cooling_rate": cooling_rate,
                "max_iterations": max_iterations,
            },
            ensure_ascii=False,
        ),
        summary=json.dumps(summary, ensure_ascii=False),
        duration_ms=duration_ms,
    )
    db.add(run_log)
    db.commit()
    db.refresh(schedule)

    return ScheduleGenerateResponse(schedule=schedule, summary=summary)


@router.get("", response_model=list[ScheduleRead])
def list_schedules(db: Session = Depends(get_db)):
    return db.scalars(select(Schedule).order_by(Schedule.created_at.desc())).all()


@router.get("/{schedule_id}/summary")
def schedule_summary(schedule_id: int, db: Session = Depends(get_db)):
    """某方案的结果摘要（FR-8.4/9.4），从最近一次执行记录解析并附带耗时。"""
    if db.get(Schedule, schedule_id) is None:
        raise HTTPException(status_code=404, detail="排课方案不存在")

    run_log = db.scalar(
        select(ScheduleRunLog)
        .where(ScheduleRunLog.schedule_id == schedule_id)
        .order_by(ScheduleRunLog.created_at.desc())
    )
    summary: dict = {}
    duration_ms = 0
    if run_log is not None:
        try:
            summary = json.loads(run_log.summary)
        except json.JSONDecodeError:
            summary = {}
        duration_ms = run_log.duration_ms
    return {**summary, "duration_ms": duration_ms}


@router.get("/runs", response_model=list[ScheduleRunLogRead])
def list_run_logs(db: Session = Depends(get_db)):
    return db.scalars(
        select(ScheduleRunLog).order_by(ScheduleRunLog.created_at.desc())
    ).all()


@router.get("/runs/{run_id}", response_model=ScheduleRunLogRead)
def get_run_log(run_id: int, db: Session = Depends(get_db)):
    run_log = db.get(ScheduleRunLog, run_id)
    if run_log is None:
        raise HTTPException(status_code=404, detail="执行记录不存在")
    return run_log


@router.get("/{schedule_id}/items", response_model=list[ScheduleItemDetailRead])
def list_schedule_items(
    schedule_id: int,
    student_id: int | None = None,
    db: Session = Depends(get_db),
):
    """方案的课表条目；带冲突标记。传 student_id 时只返回该生选课范围内的条目。"""
    schedule = db.get(Schedule, schedule_id)
    if schedule is None:
        raise HTTPException(status_code=404, detail="排课方案不存在")

    enrolled: set[int] = set()
    if student_id is not None:
        enrolled = set(
            db.scalars(
                select(StudentEnrollment.course_id).where(
                    StudentEnrollment.student_id == student_id
                )
            ).all()
        )
        # 学生还没勾选课程时，退回到他导入的个人课表
        if not enrolled:
            personal = db.scalar(
                select(Schedule)
                .where(Schedule.owner_user_id == student_id)
                .order_by(Schedule.created_at.desc())
            )
            if personal is not None:
                schedule = personal

    stmt = (
        select(
            ScheduleItem.id,
            ScheduleItem.schedule_id,
            ScheduleItem.course_id,
            Course.name.label("course_name"),
            Course.code.label("course_code"),
            Course.teacher_id,
            Course.class_id,
            Teacher.name.label("teacher_name"),
            Class.name.label("class_name"),
            ScheduleItem.timeslot_id,
            TimeSlot.day_of_week,
            TimeSlot.start_period,
            TimeSlot.end_period,
            ScheduleItem.classroom_id,
            ScheduleItem.weeks,
            Classroom.name.label("classroom_name"),
            Classroom.room_type,
        )
        .join(Course, ScheduleItem.course_id == Course.id)
        .join(Teacher, Course.teacher_id == Teacher.id)
        .join(Class, Course.class_id == Class.id)
        .join(TimeSlot, ScheduleItem.timeslot_id == TimeSlot.id)
        .join(Classroom, ScheduleItem.classroom_id == Classroom.id)
        .where(ScheduleItem.schedule_id == schedule.id)
        .order_by(TimeSlot.day_of_week, TimeSlot.start_period)
    )
    rows = db.execute(stmt).all()
    items = [dict(row._mapping) for row in rows]
    for it in items:
        it["conflict"] = False
        it["conflict_types"] = []

    # 同方案内两两比对，标记教师/班级/教室时间重叠的条目
    for i, a in enumerate(items):
        for b in items[i + 1 :]:
            if a["day_of_week"] != b["day_of_week"]:
                continue
            if a["start_period"] > b["end_period"] or b["start_period"] > a["end_period"]:
                continue
            kinds = []
            if a["teacher_id"] == b["teacher_id"]:
                kinds.append("教师")
            if a["class_id"] == b["class_id"]:
                kinds.append("班级")
            if a["classroom_id"] == b["classroom_id"]:
                kinds.append("教室")
            if kinds:
                for it in (a, b):
                    it["conflict"] = True
                    it["conflict_types"] = sorted(set(it["conflict_types"]) | set(kinds))

    # 学生维度：只保留该生选课范围内的条目（未选课时上面已切到个人课表）
    if enrolled:
        items = [it for it in items if it["course_id"] in enrolled]

    return [ScheduleItemDetailRead(**it) for it in items]


@router.put("/{schedule_id}/default", response_model=ScheduleRead)
def set_default_schedule(schedule_id: int, db: Session = Depends(get_db)):
    schedule = db.get(Schedule, schedule_id)
    if schedule is None:
        raise HTTPException(status_code=404, detail="排课方案不存在")

    for s in db.scalars(select(Schedule).where(Schedule.is_default.is_(True))).all():
        s.is_default = False
    schedule.is_default = True
    db.commit()
    db.refresh(schedule)
    return schedule


@router.delete("/{schedule_id}", dependencies=[Depends(require_permission("schedule:manage"))])
def delete_schedule(schedule_id: int, db: Session = Depends(get_db)):
    """删除排课方案（当前生效方案需先切换后才可删除）。"""
    schedule = db.get(Schedule, schedule_id)
    if schedule is None:
        raise HTTPException(status_code=404, detail="排课方案不存在")
    if schedule.is_default:
        raise HTTPException(status_code=400, detail="当前生效方案不可删除，请先切换默认方案")

    db.execute(delete(ScheduleAdjustLog).where(ScheduleAdjustLog.schedule_id == schedule_id))
    db.execute(delete(ScheduleItem).where(ScheduleItem.schedule_id == schedule_id))
    db.execute(delete(ScheduleRunLog).where(ScheduleRunLog.schedule_id == schedule_id))
    db.delete(schedule)
    db.commit()
    return {"message": "删除成功"}


@router.post("/items/conflict-check", response_model=ConflictCheckResponse)
def conflict_check(payload: ConflictCheckRequest, db: Session = Depends(get_db)):
    """冲突检测：假设把某课程排到某 (时间段, 教室)，返回冲突列表。"""
    course = db.get(Course, payload.course_id)
    timeslot = db.get(TimeSlot, payload.timeslot_id)
    classroom = db.get(Classroom, payload.classroom_id)
    if course is None or timeslot is None or classroom is None:
        raise HTTPException(status_code=404, detail="课程/时间段/教室不存在")
    conflicts = _check_conflicts(db, payload.schedule_id, course, timeslot, classroom)
    return ConflictCheckResponse(has_conflict=bool(conflicts), conflicts=conflicts)


@router.put("/items/{item_id}", response_model=ScheduleItemRead)
def adjust_item(
    item_id: int,
    payload: ScheduleItemAdjustRequest,
    db: Session = Depends(get_db),
    operator: User = Depends(require_permission("schedule:adjust")),
):
    """调课：修改某条目的时间段或教室，先做冲突检测，成功则写调课日志。"""
    item = db.get(ScheduleItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="排课条目不存在")
    course = db.get(Course, item.course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="课程不存在")

    target_timeslot_id = (
        payload.timeslot_id if payload.timeslot_id is not None else item.timeslot_id
    )
    target_classroom_id = (
        payload.classroom_id if payload.classroom_id is not None else item.classroom_id
    )
    timeslot = db.get(TimeSlot, target_timeslot_id)
    classroom = db.get(Classroom, target_classroom_id)
    if timeslot is None or classroom is None:
        raise HTTPException(status_code=404, detail="时间段或教室不存在")

    conflicts = _check_conflicts(
        db, item.schedule_id, course, timeslot, classroom, exclude_item_id=item.id
    )
    if conflicts:
        raise HTTPException(status_code=409, detail=[c.model_dump() for c in conflicts])

    db.add(
        ScheduleAdjustLog(
            schedule_item_id=item.id,
            schedule_id=item.schedule_id,
            course_id=item.course_id,
            before_timeslot_id=item.timeslot_id,
            before_classroom_id=item.classroom_id,
            after_timeslot_id=target_timeslot_id,
            after_classroom_id=target_classroom_id,
            operator_id=operator.id,
            operator_name=operator.username,
        )
    )
    item.timeslot_id = target_timeslot_id
    item.classroom_id = target_classroom_id
    db.commit()
    db.refresh(item)
    return item


@router.get("/adjust-logs", response_model=list[ScheduleAdjustLogRead])
def list_all_adjust_logs(schedule_id: int | None = None, db: Session = Depends(get_db)):
    """全量调课日志（可按方案过滤），供执行记录页展示。"""
    stmt = select(ScheduleAdjustLog).order_by(ScheduleAdjustLog.created_at.desc())
    if schedule_id is not None:
        stmt = stmt.where(ScheduleAdjustLog.schedule_id == schedule_id)
    return db.scalars(stmt).all()


@router.get("/{schedule_id}/adjust-logs", response_model=list[ScheduleAdjustLogRead])
def list_adjust_logs(schedule_id: int, db: Session = Depends(get_db)):
    return db.scalars(
        select(ScheduleAdjustLog)
        .where(ScheduleAdjustLog.schedule_id == schedule_id)
        .order_by(ScheduleAdjustLog.created_at.desc())
    ).all()
