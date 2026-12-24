"""排课相关路由：触发模拟退火算法、查询课表、方案版本与执行记录。"""
import json
import math
import re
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
    ConflictParty,
    ConflictPair,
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
    # 学期周数：总学时 ÷ 学期周数 折算每周节数
    "semester_weeks": 17,
}


def _week_set(raw: str | None) -> set[int] | None:
    """解析周次字符串为周次集合；空字符串返回 None（表示全部周）。"""
    text = (raw or "").strip()
    if not text:
        return None
    weeks: set[int] = set()
    for part in re.split(r"[,，]", text):
        m = re.match(r"^(\d+)(?:-(\d+))?(单|双)?$", part.strip())
        if not m:
            continue
        a = int(m.group(1))
        b = int(m.group(2) or a)
        parity = m.group(3)
        for w in range(a, b + 1):
            if parity == "单" and w % 2 == 0:
                continue
            if parity == "双" and w % 2 == 1:
                continue
            weeks.add(w)
    return weeks or None


def _weeks_overlap(a: str | None, b: str | None) -> bool:
    """两个周次字符串是否有交集（空表示全部周，与任何周次都重叠）。"""
    sa, sb = _week_set(a), _week_set(b)
    if sa is None or sb is None:
        return True
    return bool(sa & sb)


def _parse_weeks_plan(raw: str | None) -> list[dict]:
    """解析课程保存的周次计划 JSON。"""
    if not raw:
        return []
    try:
        plan = json.loads(raw)
    except (TypeError, ValueError):
        return []
    if not isinstance(plan, list):
        return []
    result = []
    for item in plan:
        if isinstance(item, dict):
            result.append({"span": int(item.get("span") or 0), "weeks": item.get("weeks") or ""})
    return result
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


_WEEK_CN = ["一", "二", "三", "四", "五", "六", "日"]


def _day_label(day: int) -> str:
    return f"周{_WEEK_CN[day - 1]}"


def _time_label(day: int, start: int, end: int) -> str:
    return f"{_day_label(day)} 第{start}-{end}节"


def _slots_overlap(day1, start1, end1, day2, start2, end2) -> bool:
    """两个时间段是否重叠（同一天且节次区间相交，节次端点含边界）。"""
    if day1 != day2:
        return False
    return not (end1 < start2 or end2 < start1)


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
    weeks: str | None = None,
) -> list[ConflictItem]:
    """检测把某课程排到某 (时间段, 教室) 是否与其他条目/自身约束冲突。

    只与「同一时间段且周次重叠」的条目比较；排除正在调整的条目本身。
    """
    conflicts: list[ConflictItem] = []
    cls = db.get(Class, course.class_id)
    teacher = db.get(Teacher, course.teacher_id)

    # 要检测的这条课的上课周次：优先取被调整条目的 weeks
    target_weeks = weeks
    if exclude_item_id is not None:
        own = db.get(ScheduleItem, exclude_item_id)
        if own is not None:
            target_weeks = own.weeks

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

    # H1/H3 与其他条目冲突（同时间段且周次重叠才比较；同班并行选修不算冲突）
    rows = db.execute(
        select(
            ScheduleItem.id,
            ScheduleItem.course_id,
            Course.teacher_id,
            Course.name.label("course_name"),
            Teacher.name.label("teacher_name"),
            ScheduleItem.classroom_id,
            Classroom.name.label("classroom_name"),
            ScheduleItem.weeks,
            TimeSlot.day_of_week,
            TimeSlot.start_period,
            TimeSlot.end_period,
        )
        .join(Course, ScheduleItem.course_id == Course.id)
        .join(Teacher, Course.teacher_id == Teacher.id)
        .join(Classroom, ScheduleItem.classroom_id == Classroom.id)
        .join(TimeSlot, ScheduleItem.timeslot_id == TimeSlot.id)
        .where(ScheduleItem.schedule_id == schedule_id)
    ).all()

    # 课程→选课学生集合（用于学生冲突判定）
    course_students_map: dict[int, set[int]] = {}
    plan_course_ids = {r[1] for r in rows}
    if plan_course_ids:
        for cid, sid in db.execute(
            select(StudentEnrollment.course_id, StudentEnrollment.student_id)
            .where(StudentEnrollment.course_id.in_(plan_course_ids))
        ).all():
            course_students_map.setdefault(cid, set()).add(sid)

    for (
        item_id, item_course_id, t_id, cname, tname, room_id, rname, o_weeks, day, start, end,
    ) in rows:
        if exclude_item_id is not None and item_id == exclude_item_id:
            continue
        if not _slots_overlap(
            timeslot.day_of_week, timeslot.start_period, timeslot.end_period,
            day, start, end,
        ):
            continue
        # 周次不重叠（例如一门课只上前半学期）不算冲突
        if not _weeks_overlap(target_weeks, o_weeks):
            continue
        label = _time_label(day, start, end)
        if t_id == course.teacher_id:
            conflicts.append(
                ConflictItem(
                    type="TEACHER_CONFLICT",
                    message=f"教师时间冲突：与「{cname}」（{tname}，{label}）冲突",
                    course_id=None,
                    course_name=cname,
                    teacher_name=tname,
                    classroom_name=rname,
                    time_label=label,
                )
            )
        if room_id == classroom.id:
            conflicts.append(
                ConflictItem(
                    type="CLASSROOM_CONFLICT",
                    message=f"教室已被占用：与「{cname}」（{rname}，{label}）冲突",
                    course_id=None,
                    course_name=cname,
                    teacher_name=tname,
                    classroom_name=rname,
                    time_label=label,
                )
            )
        if course_students_map.get(course.id, set()) & course_students_map.get(item_course_id, set()):
            conflicts.append(
                ConflictItem(
                    type="STUDENT_CONFLICT",
                    message=f"学生时间冲突：与「{cname}」（{tname}，{label}）冲突",
                    course_id=None,
                    course_name=cname,
                    teacher_name=tname,
                    classroom_name=rname,
                    time_label=label,
                )
            )

    # H7 连堂：每次课所占时间段的节数必须等于该课程计划的连堂节数
    if course.need_continuous:
        allowed: set[int] = set()
        for p in _parse_weeks_plan(course.weeks_plan):
            if p.get("span"):
                allowed.add(int(p["span"]))
        if not allowed:
            allowed = {course.continuous_size or 2}
        span = timeslot.end_period - timeslot.start_period + 1
        if span not in allowed:
            need_desc = "、".join(str(x) for x in sorted(allowed))
            conflicts.append(
                ConflictItem(
                    type="CONTINUOUS",
                    message=f"连堂节数不符：该课程每次课需连续 {need_desc} 节，所选时间段为 {span} 节",
                )
            )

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

    # 排课限制：参与排课的班级必须至少有一名学生，否则不允许排课
    class_ids = {c.class_id for c in courses}
    student_counts = dict(
        db.execute(
            select(User.class_id, func.count(User.id))
            .where(User.role == "student", User.class_id.in_(class_ids))
            .group_by(User.class_id)
        ).all()
    )
    empty_classes = sorted(
        class_map[cid].name if cid in class_map else f"#{cid}"
        for cid in class_ids
        if not student_counts.get(cid)
    )
    if empty_classes:
        raise HTTPException(
            status_code=400,
            detail=f"以下班级还没有学生，无法排课：{'、'.join(empty_classes)}。请先在「班级管理 → 学生名单」中分配学生",
        )

    rules = _read_config(db, "rules", DEFAULT_RULES)
    switches = _read_config(db, "switches", DEFAULT_SWITCHES)
    try:
        semester_weeks = int(rules.get("semester_weeks") or DEFAULT_RULES["semester_weeks"])
    except (TypeError, ValueError):
        semester_weeks = DEFAULT_RULES["semester_weeks"]
    if semester_weeks < 1:
        semester_weeks = DEFAULT_RULES["semester_weeks"]

    # 按学生排课：班级内至少有一名学生选了这门课，这门课才参与排课
    class_students: dict[int, set[int]] = {}
    for sid, cid in db.execute(
        select(User.id, User.class_id).where(User.role == "student")
    ).all():
        if cid is not None:
            class_students.setdefault(cid, set()).add(sid)

    course_by_id = {c.id: c for c in courses}
    course_students: dict[int, set[int]] = {}
    student_course_order: dict[int, list[int]] = {}
    for sid, cid in db.execute(
        select(StudentEnrollment.student_id, StudentEnrollment.course_id)
    ).all():
        c = course_by_id.get(cid)
        if c is None:
            continue
        if sid not in class_students.get(c.class_id, set()):
            continue
        course_students.setdefault(cid, set()).add(sid)
        student_course_order.setdefault(sid, []).append(cid)

    participating = [c for c in courses if course_students.get(c.id)]
    if not participating:
        raise HTTPException(
            status_code=400,
            detail="本班还没有学生选课，无法排课。请先在「本班课表 → 选择我的课」中勾选课程",
        )

    # 按学生逐个排课：依次遍历学生，把其选中的课程加入排课顺序（同一课程只排一次）
    ordered_courses: list[Course] = []
    added: set[int] = set()
    for sid in sorted(student_course_order):
        for cid in student_course_order[sid]:
            if cid in course_by_id and cid not in added and course_students.get(cid):
                added.add(cid)
                ordered_courses.append(course_by_id[cid])
    for c in participating:
        if c.id not in added:
            added.add(c.id)
            ordered_courses.append(c)

    alg_courses = []
    for c in ordered_courses:
        cls = class_map.get(c.class_id)
        teacher = teacher_map.get(c.teacher_id)
        # 有总学时的课程按「总学时 ÷ 学期周数」折算每周节数（向上取整，至少 1 节）
        weekly_hours = c.weekly_hours
        if c.total_hours:
            weekly_hours = max(1, math.ceil(c.total_hours / semester_weeks))
        alg_courses.append(
            CourseInput(
                course_id=c.id,
                teacher_id=c.teacher_id,
                class_id=c.class_id,
                student_count=cls.student_count if cls else 0,
                weekly_hours=weekly_hours,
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
                student_ids=course_students.get(c.id, set()),
                total_hours=c.total_hours,
                weeks_plan=_parse_weeks_plan(c.weeks_plan),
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
                weeks=lesson.weeks,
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

    # 按当前课表条目实时重算冲突课程数（教师/教室/学生时间重叠），与页面标红保持一致
    rows = db.execute(
        select(
            ScheduleItem.course_id,
            Course.teacher_id,
            ScheduleItem.classroom_id,
            ScheduleItem.weeks,
            TimeSlot.day_of_week,
            TimeSlot.start_period,
            TimeSlot.end_period,
        )
        .join(Course, Course.id == ScheduleItem.course_id)
        .join(TimeSlot, TimeSlot.id == ScheduleItem.timeslot_id)
        .where(ScheduleItem.schedule_id == schedule_id)
    ).all()
    items = [dict(r._mapping) for r in rows]
    course_students_map: dict[int, set[int]] = {}
    plan_course_ids = {it["course_id"] for it in items}
    if plan_course_ids:
        for cid, sid in db.execute(
            select(StudentEnrollment.course_id, StudentEnrollment.student_id)
            .where(StudentEnrollment.course_id.in_(plan_course_ids))
        ).all():
            course_students_map.setdefault(cid, set()).add(sid)
    conflict_courses: set[int] = set()
    for i, a in enumerate(items):
        for b in items[i + 1 :]:
            if a["day_of_week"] != b["day_of_week"]:
                continue
            if a["start_period"] > b["end_period"] or b["start_period"] > a["end_period"]:
                continue
            if not _weeks_overlap(a.get("weeks"), b.get("weeks")):
                continue
            if (
                a["teacher_id"] == b["teacher_id"]
                or a["classroom_id"] == b["classroom_id"]
                or (course_students_map.get(a["course_id"], set()) & course_students_map.get(b["course_id"], set()))
            ):
                conflict_courses.add(a["course_id"])
                conflict_courses.add(b["course_id"])
    summary["conflicts"] = len(conflict_courses)
    tasks = summary.get("tasks")
    if tasks:
        for t in tasks:
            if t.get("course_id") in conflict_courses and t.get("status") == "SCHEDULED":
                t["status"] = "CONFLICT"
        scheduled = sum(1 for t in tasks if t.get("status") == "SCHEDULED")
        conflicts = sum(1 for t in tasks if t.get("status") == "CONFLICT")
        total = summary.get("total_tasks") or len(tasks)
        summary["scheduled"] = scheduled
        summary["conflicts"] = conflicts
        summary["unscheduled"] = total - scheduled
        summary["success_rate"] = round(scheduled / total, 4) if total else 0.0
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

    stmt = (
        select(
            ScheduleItem.id,
            ScheduleItem.schedule_id,
            ScheduleItem.course_id,
            Course.name.label("course_name"),
            Course.code.label("course_code"),
            Course.teacher_id,
            Course.class_id,
            Course.co_teachers,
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
        co = it.pop("co_teachers", None)
        if co:
            it["teacher_name"] = f"{it['teacher_name']}、{co}"
        it["conflict"] = False
        it["conflict_types"] = []

    # 课程→选课学生集合（用于学生冲突判定：同一学生选的两门课时间重叠）
    course_students_map: dict[int, set[int]] = {}
    plan_course_ids = {it["course_id"] for it in items}
    if plan_course_ids:
        for cid, sid in db.execute(
            select(StudentEnrollment.course_id, StudentEnrollment.student_id)
            .where(StudentEnrollment.course_id.in_(plan_course_ids))
        ).all():
            course_students_map.setdefault(cid, set()).add(sid)

    # 同方案内两两比对，标记教师/教室/学生时间重叠的条目（周次不重叠不算冲突）
    for i, a in enumerate(items):
        for b in items[i + 1 :]:
            if a["day_of_week"] != b["day_of_week"]:
                continue
            if a["start_period"] > b["end_period"] or b["start_period"] > a["end_period"]:
                continue
            if not _weeks_overlap(a.get("weeks"), b.get("weeks")):
                continue
            kinds = []
            if a["teacher_id"] == b["teacher_id"]:
                kinds.append("教师")
            if a["classroom_id"] == b["classroom_id"]:
                kinds.append("教室")
            if course_students_map.get(a["course_id"], set()) & course_students_map.get(b["course_id"], set()):
                kinds.append("学生")
            if kinds:
                for it in (a, b):
                    it["conflict"] = True
                    it["conflict_types"] = sorted(set(it["conflict_types"]) | set(kinds))

    # 学生维度：只保留该生选课范围内的条目
    if enrolled:
        items = [it for it in items if it["course_id"] in enrolled]

    return [ScheduleItemDetailRead(**it) for it in items]


@router.get("/{schedule_id}/conflicts", response_model=list[ConflictPair])
def schedule_conflicts(schedule_id: int, db: Session = Depends(get_db)):
    """返回方案中两两冲突的课程对（同一天时段重叠且同教师或同教室）。"""
    schedule = db.get(Schedule, schedule_id)
    if schedule is None:
        raise HTTPException(status_code=404, detail="排课方案不存在")

    rows = db.execute(
        select(
            ScheduleItem.course_id,
            Course.name.label("course_name"),
            Course.code.label("course_code"),
            Course.teacher_id,
            Teacher.name.label("teacher_name"),
            ScheduleItem.classroom_id,
            Classroom.name.label("classroom_name"),
            ScheduleItem.weeks,
            TimeSlot.day_of_week,
            TimeSlot.start_period,
            TimeSlot.end_period,
        )
        .join(Course, ScheduleItem.course_id == Course.id)
        .join(Teacher, Course.teacher_id == Teacher.id)
        .join(Classroom, ScheduleItem.classroom_id == Classroom.id)
        .join(TimeSlot, ScheduleItem.timeslot_id == TimeSlot.id)
        .where(ScheduleItem.schedule_id == schedule_id)
    ).all()

    items = [dict(r._mapping) for r in rows]
    pairs: list[ConflictPair] = []
    course_students_map: dict[int, set[int]] = {}
    plan_course_ids = {it["course_id"] for it in items}
    if plan_course_ids:
        for cid, sid in db.execute(
            select(StudentEnrollment.course_id, StudentEnrollment.student_id)
            .where(StudentEnrollment.course_id.in_(plan_course_ids))
        ).all():
            course_students_map.setdefault(cid, set()).add(sid)

    def party(x: dict) -> ConflictParty:
        return ConflictParty(
            course_id=x["course_id"],
            course_name=x["course_name"],
            course_code=x["course_code"],
            teacher_name=x["teacher_name"],
            classroom_name=x["classroom_name"],
            time_label=_time_label(x["day_of_week"], x["start_period"], x["end_period"]),
        )

    for i, a in enumerate(items):
        for b in items[i + 1 :]:
            if not _slots_overlap(
                a["day_of_week"], a["start_period"], a["end_period"],
                b["day_of_week"], b["start_period"], b["end_period"],
            ):
                continue
            if not _weeks_overlap(a.get("weeks"), b.get("weeks")):
                continue
            kinds = []
            if a["teacher_id"] == b["teacher_id"]:
                kinds.append("教师")
            if a["classroom_id"] == b["classroom_id"]:
                kinds.append("教室")
            if course_students_map.get(a["course_id"], set()) & course_students_map.get(b["course_id"], set()):
                kinds.append("学生")
            if kinds:
                pairs.append(ConflictPair(a=party(a), b=party(b), types=kinds))
    return pairs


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
    conflicts = _check_conflicts(
        db, payload.schedule_id, course, timeslot, classroom,
        exclude_item_id=payload.item_id,
    )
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
    if conflicts and not payload.force:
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


def _serialize_adjust_logs(db: Session, logs: list[ScheduleAdjustLog]) -> list[dict]:
    """把调课日志的时间段/教室 id 解析成可读文本（如 周一 第1-2节 / 教学楼A-101）。"""
    slot_ids = {i for l in logs for i in (l.before_timeslot_id, l.after_timeslot_id) if i}
    room_ids = {i for l in logs for i in (l.before_classroom_id, l.after_classroom_id) if i}
    slots = {
        s.id: s for s in db.scalars(select(TimeSlot).where(TimeSlot.id.in_(slot_ids))).all()
    } if slot_ids else {}
    rooms = {
        r.id: r for r in db.scalars(select(Classroom).where(Classroom.id.in_(room_ids))).all()
    } if room_ids else {}

    def _slot_label(sid: int | None) -> str | None:
        s = slots.get(sid)
        return _time_label(s.day_of_week, s.start_period, s.end_period) if s else None

    out: list[dict] = []
    for log in logs:
        d = ScheduleAdjustLogRead.model_validate(log).model_dump()
        d["before_time_label"] = _slot_label(log.before_timeslot_id)
        d["after_time_label"] = _slot_label(log.after_timeslot_id)
        d["before_classroom_name"] = rooms[log.before_classroom_id].name if log.before_classroom_id in rooms else None
        d["after_classroom_name"] = rooms[log.after_classroom_id].name if log.after_classroom_id in rooms else None
        out.append(d)
    return out


@router.get("/adjust-logs", response_model=list[ScheduleAdjustLogRead])
def list_all_adjust_logs(schedule_id: int | None = None, db: Session = Depends(get_db)):
    """全量调课日志（可按方案过滤），供执行记录页展示。"""
    stmt = select(ScheduleAdjustLog).order_by(ScheduleAdjustLog.created_at.desc())
    if schedule_id is not None:
        stmt = stmt.where(ScheduleAdjustLog.schedule_id == schedule_id)
    logs = db.scalars(stmt).all()
    return _serialize_adjust_logs(db, logs)


@router.get("/{schedule_id}/adjust-logs", response_model=list[ScheduleAdjustLogRead])
def list_adjust_logs(schedule_id: int, db: Session = Depends(get_db)):
    logs = db.scalars(
        select(ScheduleAdjustLog)
        .where(ScheduleAdjustLog.schedule_id == schedule_id)
        .order_by(ScheduleAdjustLog.created_at.desc())
    ).all()
    return _serialize_adjust_logs(db, logs)
