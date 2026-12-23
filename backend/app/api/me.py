"""个人课表接口：教师查看本人课表，学生查看本班课表（场景四/六）。"""
import re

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
    """教师看本人课表，学生看本班课表（只显示自己勾选的课程）。

    学生勾选的课程用于排课时确定其课表范围；可通过 term 指定学期。
    """
    default_plan = db.scalar(
        select(Schedule)
        .where(Schedule.is_default.is_(True))
        .order_by(Schedule.created_at.desc())
    )

    enrolled = (
        _enrolled_course_ids(db, current_user.id)
        if current_user.role == "student"
        else set()
    )

    candidates: list[Schedule] = []
    if default_plan is not None:
        candidates.append(default_plan)
    # 学生：再补充「含本班条目」的其他方案，以便按学期查看
    if current_user.role == "student" and current_user.class_id:
        for s in db.scalars(
            select(Schedule)
            .join(ScheduleItem, ScheduleItem.schedule_id == Schedule.id)
            .join(Course, Course.id == ScheduleItem.course_id)
            .where(Course.class_id == current_user.class_id)
            .order_by(Schedule.created_at.desc())
            .distinct()
            .limit(20)
        ).all():
            if all(s.id != c.id for c in candidates):
                candidates.append(s)
    if not candidates:
        return {"list": [], "terms": [], "term": term or "", "enrolled_count": len(enrolled)}

    def build_stmt(schedule: Schedule):
        stmt = _item_stmt().where(ScheduleItem.schedule_id == schedule.id)
        if term:
            stmt = stmt.where(Course.term == term)
        if current_user.role == "teacher":
            teacher = db.scalar(select(Teacher).where(Teacher.user_id == current_user.id))
            stmt = stmt.where(Course.teacher_id == (teacher.id if teacher else -1))
        elif current_user.role == "student":
            # 班级课表是全班并集，只保留学生勾选的课程
            stmt = stmt.where(Course.class_id == (current_user.class_id or -1))
            stmt = stmt.where(Course.id.in_(enrolled) if enrolled else Course.id == -1)
        return stmt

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
        if current_user.role == "student":
            stmt = stmt.where(Course.class_id == (current_user.class_id or -1))
        terms.update(t for t in db.scalars(stmt).all() if t)

    source = "teacher" if current_user.role == "teacher" else "class"

    item_list = []
    for row in rows:
        data = dict(row._mapping)
        co = data.pop("co_teachers", None)
        if co:
            data["teacher_name"] = f"{data['teacher_name']}、{co}"
        data["conflict"] = False
        data["conflict_types"] = []
        item_list.append(data)
    _mark_conflicts(db, item_list)

    return {
        "list": [ScheduleItemDetailRead(**it) for it in item_list],
        "source": source,
        "schedule_name": schedule.name,
        "terms": sorted(terms, reverse=True),
        "term": term or "",
        "enrolled_count": len(enrolled),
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
    """两个周次字符串是否有交集（空表示全部周）。"""
    sa, sb = _week_set(a), _week_set(b)
    if sa is None or sb is None:
        return True
    return bool(sa & sb)


def _mark_conflicts(db: Session, items: list[dict]) -> None:
    """按教师/教室/学生时间重叠标记冲突，与「课表可视化」保持一致。"""
    course_students_map: dict[int, set[int]] = {}
    course_ids = {it["course_id"] for it in items}
    if course_ids:
        for cid, sid in db.execute(
            select(StudentEnrollment.course_id, StudentEnrollment.student_id)
            .where(StudentEnrollment.course_id.in_(course_ids))
        ).all():
            course_students_map.setdefault(cid, set()).add(sid)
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
                "teacher_name": f"{teacher_name}、{c.co_teachers}" if c.co_teachers else teacher_name,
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
    """保存学生自己的选课（整份覆盖，只接受本班配课）；排课时按选课结果确定该生课表。"""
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

    db.commit()
    return {"count": len(course_ids)}


@router.post("/import-timetable")
def import_my_timetable(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """学生导入教务系统导出的个人课表 PDF：仅匹配本班课程并同步选课，不生成课表。"""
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
