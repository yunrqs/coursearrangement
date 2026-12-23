"""课程计划（配课）接口：筛选、Excel 导入/导出、删除引用校验（FR-3）。

课程即「班级—科目—教师—周节数—连堂规则」绑定成的排课单位。
"""
from io import BytesIO

import openpyxl
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.class_timetable_import import TimetableParseError, import_class_timetable
from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models import Course, Teacher, Class, ScheduleItem
from app.schemas import CourseRead, CourseCreate, CourseUpdate

router = APIRouter(prefix="/courses", tags=["课程计划"], dependencies=[Depends(get_current_user)])
_write = [Depends(require_permission("course:manage"))]

TEMPLATE_HEADERS = [
    "课程名称", "课程编号", "任课教师工号", "班级编号",
    "周学时", "所需教室类型", "学期", "优先级",
    "是否连堂", "连堂节数",
]


def _course_rows(db: Session, term: str | None, class_id: int | None,
                 teacher_id: int | None, keyword: str | None):
    """课程 + 教师名 + 班级名的联表查询。"""
    stmt = (
        select(Course, Teacher.name.label("teacher_name"), Class.name.label("class_name"))
        .join(Teacher, Course.teacher_id == Teacher.id)
        .join(Class, Course.class_id == Class.id)
    )
    if term:
        stmt = stmt.where(Course.term == term)
    if class_id:
        stmt = stmt.where(Course.class_id == class_id)
    if teacher_id:
        stmt = stmt.where(Course.teacher_id == teacher_id)
    if keyword:
        stmt = stmt.where(or_(Course.name.contains(keyword), Course.code.contains(keyword)))
    return db.execute(stmt.order_by(Course.id)).all()


# ---------------- 查询与维护 ----------------

@router.get("", response_model=list[CourseRead])
def list_courses(
    term: str | None = None,
    class_id: int | None = None,
    teacher_id: int | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    result = []
    for course, teacher_name, class_name in _course_rows(db, term, class_id, teacher_id, keyword):
        item = CourseRead.model_validate(course)
        item.teacher_name = teacher_name
        item.class_name = class_name
        result.append(item)
    return result


@router.post("", response_model=CourseRead, dependencies=_write)
def create_course(payload: CourseCreate, db: Session = Depends(get_db)):
    if db.scalar(select(Course).where(Course.code == payload.code)):
        raise HTTPException(status_code=400, detail="课程编号已存在")
    course = Course(**payload.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.put("/{course_id}", response_model=CourseRead, dependencies=_write)
def update_course(course_id: int, payload: CourseUpdate, db: Session = Depends(get_db)):
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="课程不存在")
    if db.scalar(select(Course).where(Course.code == payload.code, Course.id != course_id)):
        raise HTTPException(status_code=400, detail="课程编号已存在")
    for key, value in payload.model_dump().items():
        setattr(course, key, value)
    db.commit()
    db.refresh(course)
    return course


@router.delete("/{course_id}", dependencies=_write)
def delete_course(course_id: int, db: Session = Depends(get_db)):
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="课程不存在")
    ref_count = db.scalar(select(func.count()).select_from(ScheduleItem).where(ScheduleItem.course_id == course_id))
    if ref_count:
        raise HTTPException(status_code=400, detail="该课程已被排课结果引用，无法删除")
    db.delete(course)
    db.commit()
    return {"message": "删除成功"}


# ---------------- Excel 模板下载 ----------------

@router.get("/template")
def download_template():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "课程计划"
    ws.append(TEMPLATE_HEADERS)
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=course_template.xlsx"},
    )


# ---------------- Excel 批量导入 ----------------

@router.post("/import", dependencies=_write)
def import_courses(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        wb = openpyxl.load_workbook(file.file, read_only=True, data_only=True)
    except Exception:
        raise HTTPException(status_code=400, detail="无法解析 Excel 文件")

    ws = wb.active
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    created = 0
    errors: list[str] = []

    for idx, row in enumerate(rows, start=2):
        if not row or all(c in (None, "") for c in row):
            continue

        values = list(row) + [None] * (len(TEMPLATE_HEADERS) - len(row))
        name, code, teacher_code, class_code, weekly_hours, room_type, term, priority, continuous_flag, continuous_size = values[:10]

        if not name or not code or not teacher_code or not class_code:
            errors.append(f"第{idx}行：课程名称/编号/教师工号/班级编号为必填")
            continue

        teacher = db.scalar(select(Teacher).where(Teacher.code == str(teacher_code).strip()))
        if teacher is None:
            errors.append(f"第{idx}行：教师工号 {teacher_code} 不存在")
            continue

        cls = db.scalar(select(Class).where(Class.code == str(class_code).strip()))
        if cls is None:
            errors.append(f"第{idx}行：班级编号 {class_code} 不存在")
            continue

        code_str = str(code).strip()
        if db.scalar(select(Course).where(Course.code == code_str)):
            errors.append(f"第{idx}行：课程编号 {code_str} 已存在")
            continue

        need_continuous = continuous_flag in (True, 1, "1", "是", "true", "True")
        db.add(Course(
            name=str(name).strip(),
            code=code_str,
            teacher_id=teacher.id,
            class_id=cls.id,
            weekly_hours=int(weekly_hours or 2),
            need_room_type=str(room_type).strip() if room_type else None,
            term=str(term).strip() if term else None,
            priority_level=int(priority or 0),
            need_continuous=bool(need_continuous),
            continuous_size=int(continuous_size or 2),
        ))
        created += 1

    db.commit()
    return {"total": len(rows), "created": created, "failed": len(errors), "errors": errors}


# ---------------- 班级课表导入（教务系统导出文件） ----------------

@router.post("/import-class-timetable", dependencies=_write)
def import_class_timetable_api(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """导入教务系统导出的班级课表（.xls/.xlsx）。

    自动补齐班级/教师/教室/时间段，仅生成「课程计划」配课数据，不生成排课方案；
    同班同一时段的多门课（学生选课不同）全部保留，随后在「排课」中触发算法产出课表。
    """
    content = file.file.read()
    try:
        result = import_class_timetable(db, content, file.filename or "")
    except TimetableParseError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        db.rollback()
        raise
    db.commit()
    return result


# ---------------- Excel 导出 ----------------

@router.get("/export")
def export_courses(
    term: str | None = None,
    class_id: int | None = None,
    teacher_id: int | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "课程计划"
    ws.append(TEMPLATE_HEADERS)

    for course, teacher_name, class_name in _course_rows(db, term, class_id, teacher_id, keyword):
        ws.append([
            course.name, course.code, teacher_name, class_name,
            course.weekly_hours, course.need_room_type or "", course.term or "",
            course.priority_level, "是" if course.need_continuous else "否",
            course.continuous_size,
        ])

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=course_export.xlsx"},
    )
