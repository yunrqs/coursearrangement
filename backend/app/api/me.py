"""个人课表接口：教师查看本人课表，学生查看个人/本班课表（场景四/六）。"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.class_timetable_import import import_personal_timetable
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import (
    User,
    Teacher,
    Schedule,
    ScheduleItem,
    ScheduleAdjustLog,
    ScheduleRunLog,
    Course,
    Class,
    Classroom,
    StudentEnrollment,
    TimeSlot,
)
from app.schemas import EnrollmentSaveRequest, ScheduleItemDetailRead
from app.timetable_pdf import PersonalTimetableError

router = APIRouter(prefix="/me", tags=["个人课表"], dependencies=[Depends(get_current_user)])


@router.get("/schedule")
def my_schedule(
    term: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """学生优先返回自己导入的个人课表，否则返回默认方案：教师看本人，学生看本班。

    可通过 term 指定学期；返回 terms 供前端做学期切换。
    """
    personal = None
    if current_user.role == "student":
        personal = db.scalar(
            select(Schedule)
            .where(Schedule.owner_user_id == current_user.id)
            .order_by(Schedule.created_at.desc())
        )
    default_plan = db.scalar(
        select(Schedule)
        .where(Schedule.is_default.is_(True))
        .order_by(Schedule.created_at.desc())
    )

    # 学生自己勾选的选课优先：有选课记录时不再直接展示个人课表 PDF 的全量数据
    enrolled = (
        _enrolled_course_ids(db, current_user.id)
        if current_user.role == "student"
        else set()
    )

    candidates: list[Schedule] = []
    # 导入的个人课表最准确，优先展示；没有个人课表时才按选课过滤班级方案
    if personal is not None:
        candidates.append(personal)
    if default_plan is not None:
        candidates.append(default_plan)
    # 学生：再补充「含本班条目」的其他方案（如导入的班级课表），以便按学期查看
    if current_user.role == "student" and current_user.class_id:
        for s in db.scalars(
            select(Schedule)
            .join(ScheduleItem, ScheduleItem.schedule_id == Schedule.id)
            .join(Course, Course.id == ScheduleItem.course_id)
            .where(
                Schedule.owner_user_id.is_(None),
                Course.class_id == current_user.class_id,
            )
            .order_by(Schedule.created_at.desc())
            .distinct()
            .limit(20)
        ).all():
            if all(s.id != c.id for c in candidates):
                candidates.append(s)
    if not candidates:
        return {"list": [], "terms": [], "term": term or ""}

    def build_stmt(schedule: Schedule):
        stmt = _item_stmt().where(ScheduleItem.schedule_id == schedule.id)
        if term:
            stmt = stmt.where(Course.term == term)
        if current_user.role == "teacher":
            teacher = db.scalar(select(Teacher).where(Teacher.user_id == current_user.id))
            stmt = stmt.where(Course.teacher_id == (teacher.id if teacher else -1))
        elif current_user.role == "student" and schedule.owner_user_id is None:
            # 班级课表是全班并集，必须按学生自己的选课过滤
            stmt = stmt.where(Course.class_id == (current_user.class_id or -1))
            enrolled = _enrolled_course_ids(db, current_user.id)
            stmt = stmt.where(Course.id.in_(enrolled) if enrolled else Course.id == -1)
        return stmt

    # 按优先级取第一个有数据的方案：个人课表 → 默认方案 → 其他含本班条目的方案
    schedule = candidates[0]
    rows = []
    for s in candidates:
        rows = db.execute(
            build_stmt(s).order_by(TimeSlot.day_of_week, TimeSlot.start_period)
        ).all()
        if rows:
            schedule = s
            break

    terms: set[str] = set()
    for s in candidates:
        stmt = (
            select(Course.term)
            .join(ScheduleItem, ScheduleItem.course_id == Course.id)
            .where(
                ScheduleItem.schedule_id == s.id,
                Course.term.isnot(None),
                Course.term != "",
            )
            .distinct()
        )
        if current_user.role == "student" and s.owner_user_id is None:
            stmt = stmt.where(Course.class_id == (current_user.class_id or -1))
        terms.update(t for t in db.scalars(stmt).all() if t)

    source = "personal" if schedule.owner_user_id else ("teacher" if current_user.role == "teacher" else "class")
    return {
        "list": [ScheduleItemDetailRead(**row._mapping) for row in rows],
        "source": source,
        "schedule_name": schedule.name,
        "terms": sorted(terms, reverse=True),
        "term": term or "",
        "enrolled_count": len(enrolled),
    }


def _item_stmt():
    return (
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
    )


def _enrolled_course_ids(db: Session, student_id: int) -> set[int]:
    """学生已选课程 id 集合。"""
    return set(
        db.scalars(
            select(StudentEnrollment.course_id).where(
                StudentEnrollment.student_id == student_id
            )
        ).all()
    )


@router.get("/course-options")
def my_course_options(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """学生可选课程池：本行政班的全部配课，并标记自己是否已选。"""
    if current_user.role != "student" or current_user.class_id is None:
        return {"list": []}

    selected = _enrolled_course_ids(db, current_user.id)
    rows = db.execute(
        select(Course, Teacher.name)
        .join(Teacher, Course.teacher_id == Teacher.id)
        .where(Course.class_id == current_user.class_id)
        .order_by(Course.term.desc(), Course.name)
    ).all()
    return {
        "list": [
            {
                "course_id": c.id,
                "name": c.name,
                "code": c.code,
                "teacher_name": teacher_name,
                "weekly_hours": c.weekly_hours,
                "term": c.term,
                "selected": c.id in selected,
            }
            for c, teacher_name in rows
        ]
    }


@router.put("/enrollments")
def save_enrollments(
    payload: EnrollmentSaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """保存学生自己的选课（整份覆盖，只接受本班配课）。"""
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="仅学生可维护自己的选课")

    allowed = set(
        db.scalars(
            select(Course.id).where(
                Course.class_id == (current_user.class_id or -1)
            )
        ).all()
    )
    course_ids = [cid for cid in dict.fromkeys(payload.course_ids or []) if cid in allowed]

    db.execute(
        delete(StudentEnrollment).where(
            StudentEnrollment.student_id == current_user.id
        )
    )
    for cid in course_ids:
        db.add(StudentEnrollment(student_id=current_user.id, course_id=cid))

    # 手动改选课后，旧的个人课表 PDF 不再作为展示来源，直接覆盖
    cleared = False
    for old in db.scalars(
        select(Schedule).where(Schedule.owner_user_id == current_user.id)
    ).all():
        db.execute(delete(ScheduleAdjustLog).where(ScheduleAdjustLog.schedule_id == old.id))
        db.execute(delete(ScheduleRunLog).where(ScheduleRunLog.schedule_id == old.id))
        db.execute(delete(ScheduleItem).where(ScheduleItem.schedule_id == old.id))
        db.delete(old)
        cleared = True

    db.commit()
    return {"count": len(course_ids), "personal_cleared": cleared}


@router.post("/import-timetable")
def import_my_timetable(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """学生导入教务系统导出的个人课表 PDF，覆盖其旧的个人课表。"""
    if current_user.role != "student":
        raise HTTPException(status_code=403, detail="目前仅支持学生导入个人课表")
    content = file.file.read()
    try:
        result = import_personal_timetable(db, current_user, content, file.filename or "")
    except PersonalTimetableError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        db.rollback()
        raise
    db.commit()
    return result
