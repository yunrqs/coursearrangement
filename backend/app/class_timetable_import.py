"""班级课表（教务系统导出 .xls/.xlsx）解析与导入。

源文件结构
----------
第 1 行：学期、班级课表、专业等表头信息
第 2 行：节次 | | 星期一 ... 星期日
第 3 行起：上午/下午/晚上 | 一~五 | 每天的课程格
每个格子里可能有多条（同班学生选课不同，同一时段多门课），以换行分隔，格式为：

    操作系统/(1-2节)6-7周/下沙/第7教研楼中3012/王俊美/(2026-2027-1)-A0503030-03/67/68/4.0

字段依次为：课程 / 节次+周次 / 校区 / 教室 / 教师 / 学期-教学班号 / 人数 / 容量 / 学分。
周次信息当前模型没有周维度，导入时仅保留「星期 + 起止节次」，周次原样记录在返回结果里备查。
"""
from __future__ import annotations

import json
import re
from collections import Counter
from io import BytesIO

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    Class,
    Classroom,
    Course,
    StudentEnrollment,
    SysRole,
    SysUserRole,
    Teacher,
    TimeSlot,
    User,
)

DAY_LABELS = {
    "星期一": 1, "星期二": 2, "星期三": 3, "星期四": 4,
    "星期五": 5, "星期六": 6, "星期日": 7,
}

TERM_RE = re.compile(r"(\d{4}-\d{4})\s*年第\s*([12])\s*学期")
CLASS_RE = re.compile(r"(\d{6,})")
MAJOR_RE = re.compile(r"专业[:：]\s*(.+)")

# 课程/（起-止节）周次/校区/教室/教师/教学班/人数/容量/学分
ENTRY_RE = re.compile(
    r"^(?P<course>.+?)/\((?P<start>\d+)-(?P<end>\d+)节\)(?P<weeks>[^/]*)"
    r"/(?P<campus>[^/]*)/(?P<room>[^/]*)/(?P<teacher>[^/]*)/(?P<class_no>[^/]*)"
    r"(?:/(?P<n1>[^/]*))?(?:/(?P<n2>[^/]*))?(?:/(?P<credit>[^/]*))?$"
)

ROOM_TYPE_RULES = (
    ("实验室", "实验室"),
    ("机房", "机房"),
    ("计算机", "机房"),
    ("体育", "体育馆"),
    ("操场", "体育馆"),
)


class TimetableParseError(ValueError):
    """课表文件无法解析。"""


# ------------------------- 读取工作簿 -------------------------

def _read_grid(content: bytes, filename: str) -> list[list[str]]:
    lower = (filename or "").lower()
    if lower.endswith(".xls"):
        return _read_with_xlrd(content)
    return _read_with_openpyxl(content)


def _read_with_xlrd(content: bytes) -> list[list[str]]:
    try:
        import xlrd
    except ImportError as exc:  # pragma: no cover
        raise TimetableParseError("缺少 xlrd 依赖，无法解析 .xls，请先安装 xlrd") from exc

    try:
        book = xlrd.open_workbook(file_contents=content)
    except Exception as exc:
        raise TimetableParseError("无法解析 .xls 文件") from exc

    grid: list[list[str]] = []
    for sheet in book.sheets():
        for r in range(sheet.nrows):
            row = []
            for c in range(sheet.ncols):
                value = sheet.cell_value(r, c)
                if isinstance(value, float) and value == int(value):
                    value = int(value)
                row.append(str(value).strip())
            grid.append(row)
        break  # 只取第一个工作表
    return grid


def _read_with_openpyxl(content: bytes) -> list[list[str]]:
    try:
        import openpyxl
    except ImportError as exc:  # pragma: no cover
        raise TimetableParseError("缺少 openpyxl 依赖") from exc

    try:
        wb = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:
        raise TimetableParseError("无法解析 Excel 文件") from exc

    ws = wb.active
    grid: list[list[str]] = []
    for row in ws.iter_rows(values_only=True):
        grid.append(["" if v is None else str(v).strip() for v in row])
    return grid


# ------------------------- 解析 -------------------------

def _to_int(value: str | None) -> int | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def _split_teachers(raw: str) -> list[str]:
    return [x.strip() for x in re.split(r"[,，、;；]", raw or "") if x.strip()]


def parse_class_timetable(content: bytes, filename: str = "") -> dict:
    """把课表文件解析为 {班级, 学期, 专业, 条目列表}。"""
    grid = _read_grid(content, filename)
    if not grid:
        raise TimetableParseError("课表内容为空")

    term = ""
    class_code = ""
    major = ""
    for cell in grid[0]:
        if not term:
            m = TERM_RE.search(cell)
            if m:
                term = f"{m.group(1)}-{m.group(2)}"
        if not class_code and "课" in cell:
            m = CLASS_RE.search(cell)
            if m:
                class_code = m.group(1)
        if not major:
            m = MAJOR_RE.search(cell)
            if m:
                major = m.group(1).strip()

    if not class_code:
        raise TimetableParseError("未能识别班级编号（表头应包含如“24052311课表”）")

    # 表头行定位：包含“节次”的行
    header_row = None
    for idx, row in enumerate(grid[:5]):
        if any("节次" in cell for cell in row):
            header_row = idx
            break
    if header_row is None:
        raise TimetableParseError("未能识别表头行（应包含“节次”和“星期一”）")

    day_by_col: dict[int, int] = {}
    for col, cell in enumerate(grid[header_row]):
        for label, day in DAY_LABELS.items():
            if label in cell:
                day_by_col[col] = day
    if not day_by_col:
        for col in range(2, min(len(grid[header_row]), 9)):
            day_by_col[col] = col - 1

    entries: list[dict] = []
    skipped: list[dict] = []

    for row in grid[header_row + 1:]:
        if not row:
            continue
        joined = "".join(row)
        if "本学期" in joined or "打印时间" in joined:
            continue
        for col, day in day_by_col.items():
            if col >= len(row):
                continue
            text = row[col]
            if not text:
                continue
            for line in re.split(r"[\r\n]+", text):
                line = line.strip()
                if not line:
                    continue
                parsed = _parse_entry(line, day)
                if parsed is None:
                    skipped.append({"line": line, "reason": "格式无法识别"})
                else:
                    entries.append(parsed)

    if not entries:
        raise TimetableParseError("未解析到任何课程条目")

    return {"term": term, "class_code": class_code, "major": major,
            "entries": entries, "skipped": skipped}


def _parse_entry(line: str, day: int) -> dict | None:
    m = ENTRY_RE.match(line)
    if not m:
        return None
    start = _to_int(m.group("start"))
    end = _to_int(m.group("end"))
    if start is None or end is None:
        return None
    if end < start:
        start, end = end, start

    class_no = m.group("class_no") or ""
    if ")-" in class_no:
        class_no = class_no.split(")-", 1)[1]
    teachers = _split_teachers(m.group("teacher"))
    return {
        "day": day,
        "start": start,
        "end": end,
        "weeks": m.group("weeks") or "",
        "campus": m.group("campus") or "",
        "room": m.group("room") or "",
        "teachers": teachers,
        "course": m.group("course").strip(),
        "class_no": class_no.strip(),
        "n1": _to_int(m.group("n1")),
        "n2": _to_int(m.group("n2")),
        "credit": m.group("credit") or "",
        "raw": line,
    }


def _normalize_weeks(raw: str) -> str:
    """把“1-13周,15-17周”“第14周”“7-9周(单)”统一成“1-13,15-17”“14”“7-9单”。"""
    text = (raw or "").strip()
    if not text:
        return ""
    tokens: list[str] = []
    for part in re.split(r"[,，]", text):
        part = part.strip().replace("第", "").replace("周", "")
        if not part:
            continue
        parity = "单" if "单" in part else ("双" if "双" in part else "")
        part = re.sub(r"[（(]?[单双][)）]?", "", part).strip()
        if part:
            tokens.append(part + parity)
    return ",".join(tokens)


# ------------------------- 落库 -------------------------

def _room_type(room_name: str) -> str:
    for keyword, room_type in ROOM_TYPE_RULES:
        if keyword in room_name:
            return room_type
    return "普通"


def _building(room_name: str) -> str | None:
    m = re.match(r"^(.+?楼)", room_name)
    return m.group(1) if m else None


def _next_code(db: Session, model, prefix: str) -> str:
    """生成不冲突的自动编码，如 IMP-T12。"""
    existing = set(db.scalars(select(model.code)).all())
    i = 1
    while f"{prefix}{i}" in existing:
        i += 1
    return f"{prefix}{i}"


def _unique_course_code(db: Session, base: str) -> str:
    base = re.sub(r"\s+", "", base)[:20] or "IMP"
    code = base
    i = 1
    while db.scalar(select(Course.id).where(Course.code == code)):
        suffix = f"-{i}"
        code = base[: 20 - len(suffix)] + suffix
        i += 1
    return code


def _pinyin_username(name: str) -> str:
    """姓名转拼音作为登录名，如 王俊美 → wangjunmei。"""
    from pypinyin import lazy_pinyin

    base = "".join(lazy_pinyin(name or "")).lower()
    base = re.sub(r"[^a-z0-9]", "", base)
    return base or "teacher"


def _unique_username(db: Session, base: str) -> str:
    username = base
    i = 1
    while db.scalar(select(User.id).where(User.username == username)):
        i += 1
        username = f"{base}{i}"
    return username


def _ensure_teacher_account(db: Session, teacher: Teacher, stats: dict) -> None:
    """给教师档案绑定登录账号：同名教师只注册一次，默认密码 123456。"""
    if teacher.user_id:
        return
    user = db.scalar(select(User).where(User.real_name == teacher.name, User.role == "teacher"))
    if user is None:
        user = User(
            username=_unique_username(db, _pinyin_username(teacher.name)),
            password_hash=hash_password("123456"),
            role="teacher",
            real_name=teacher.name,
            status=1,
        )
        db.add(user)
        db.flush()
        role = db.scalar(select(SysRole).where(SysRole.code == "teacher"))
        if role is not None:
            db.add(SysUserRole(user_id=user.id, role_id=role.id))
        stats["accounts_created"] += 1
    teacher.user_id = user.id


def _ensure_teacher(db: Session, name: str, stats: dict) -> Teacher:
    teacher = db.scalar(select(Teacher).where(Teacher.name == name))
    if teacher is None:
        teacher = Teacher(name=name, code=_next_code(db, Teacher, "IMP-T"))
        db.add(teacher)
        db.flush()
        stats["teachers_created"] += 1
    _ensure_teacher_account(db, teacher, stats)
    return teacher


def _ensure_classroom(db: Session, name: str, capacity: int, stats: dict) -> Classroom:
    name = name or "未注明教室"
    room = db.scalar(select(Classroom).where(Classroom.name == name))
    if room is not None:
        return room
    room = Classroom(
        name=name,
        code=_next_code(db, Classroom, "IMP-R"),
        capacity=capacity or 0,
        room_type=_room_type(name),
        building=_building(name),
    )
    db.add(room)
    db.flush()
    stats["classrooms_created"] += 1
    return room


def _ensure_timeslot(db: Session, day: int, start: int, end: int, stats: dict) -> TimeSlot:
    slot = db.scalar(
        select(TimeSlot).where(
            TimeSlot.day_of_week == day,
            TimeSlot.start_period == start,
            TimeSlot.end_period == end,
        )
    )
    if slot is not None:
        return slot
    slot = TimeSlot(day_of_week=day, start_period=start, end_period=end,
                    is_teaching=True, is_fixed_rest=False)
    db.add(slot)
    db.flush()
    stats["timeslots_created"] += 1
    return slot


def _ensure_course(db: Session, cls: Class, teacher: Teacher, name: str,
                   code_hint: str, weekly_hours: int, term: str | None, stats: dict,
                   total_hours: int | None = None, continuous_size: int = 2,
                   weeks_plan: list[dict] | None = None) -> Course:
    plan_json = json.dumps(weeks_plan, ensure_ascii=False) if weeks_plan else None
    course = db.scalar(
        select(Course).where(
            Course.class_id == cls.id,
            Course.teacher_id == teacher.id,
            Course.name == name,
        )
    )
    if course is not None:
        # 旧数据没有总学时，导入时补上
        if course.total_hours is None and total_hours:
            course.total_hours = total_hours
        # 所有课程默认连堂：每次课节数取课表节次跨度（如 1-2 节 → 2，3-5 节 → 3）
        course.need_continuous = True
        if continuous_size:
            course.continuous_size = continuous_size
        if plan_json:
            course.weeks_plan = plan_json
        return course
    course = Course(
        name=name,
        code=_unique_course_code(db, f"{cls.code}-{code_hint or name}"),
        teacher_id=teacher.id,
        class_id=cls.id,
        weekly_hours=max(1, weekly_hours or 1),
        total_hours=total_hours or None,
        weeks_plan=plan_json,
        need_room_type=None,
        need_continuous=True,
        continuous_size=continuous_size or 2,
        term=term or None,
        priority_level=0,
    )
    db.add(course)
    db.flush()
    stats["courses_created"] += 1
    return course


def import_class_timetable(db: Session, content: bytes, filename: str = "") -> dict:
    """解析课表并落库：补齐班级/教师/教室/时间段，仅生成「课程计划」配课数据。

    不生成排课方案；用户随后在「排课」中触发算法才会产出第一份课表。
    """
    parsed = parse_class_timetable(content, filename)
    class_code = parsed["class_code"]
    term = parsed["term"] or None
    entries = parsed["entries"]

    stats = {
        "class_created": 0,
        "teachers_created": 0,
        "accounts_created": 0,
        "classrooms_created": 0,
        "timeslots_created": 0,
        "courses_created": 0,
    }

    def get_class() -> Class:
        cls = db.scalar(select(Class).where(Class.code == class_code))
        if cls is not None:
            return cls
        headcount = max((e["n1"] or 0) for e in entries)
        cls = Class(
            name=f"{class_code}（{parsed['major']}）" if parsed["major"] else class_code,
            code=class_code,
            student_count=headcount,
        )
        db.add(cls)
        db.flush()
        stats["class_created"] = 1
        return cls

    def get_teacher(name: str) -> Teacher:
        return _ensure_teacher(db, name, stats)

    def get_classroom(entry: dict) -> Classroom:
        # n1 为选课人数，作为教室容量参考；n2 是总学时，不再当作容量
        return _ensure_classroom(db, entry["room"], entry["n1"] or 0, stats)

    def get_timeslot(entry: dict) -> TimeSlot:
        return _ensure_timeslot(db, entry["day"], entry["start"], entry["end"], stats)

    cls = get_class()

    # 同堂多教师合并：同一（课程名、星期、起止节、教室、周次）只记一门配课，多位教师合并
    sessions: dict[tuple, dict] = {}
    for entry in entries:
        key = (
            entry["course"], entry["day"], entry["start"], entry["end"],
            entry["room"], entry.get("weeks", ""),
        )
        if key not in sessions:
            sessions[key] = dict(entry)
            sessions[key]["teacher_names"] = []
        for t in entry["teachers"] or ["未注明教师"]:
            if t not in sessions[key]["teacher_names"]:
                sessions[key]["teacher_names"].append(t)

    # 周节数：同一门课（主讲教师+课程名）一周出现多次时按节数累加，上限 12
    weekly_hours: dict[tuple[str, str], int] = {}
    # 连堂节数：取该课程各上课时段跨度的众数（如 1-2 节 → 2，3-5 节 → 3）
    span_counter: dict[tuple[str, str], Counter] = {}
    for entry in sessions.values():
        primary = entry["teacher_names"][0]
        ckey = (primary, entry["course"])
        span = entry["end"] - entry["start"] + 1
        weekly_hours[ckey] = min(12, weekly_hours.get(ckey, 0) + span)
        span_counter.setdefault(ckey, Counter())[span] += 1
    continuous_sizes = {k: cnt.most_common(1)[0][0] for k, cnt in span_counter.items()}
    # 周次计划：每门课每次课的节次跨度与上课周次（去重），供排课按周安排
    weeks_plans: dict[tuple[str, str], list[dict]] = {}
    for entry in sessions.values():
        primary = entry["teacher_names"][0]
        ckey = (primary, entry["course"])
        span = entry["end"] - entry["start"] + 1
        weeks = _normalize_weeks(entry.get("weeks", ""))
        plan = weeks_plans.setdefault(ckey, [])
        if not any(p["span"] == span and p["weeks"] == weeks for p in plan):
            plan.append({"span": span, "weeks": weeks})

    course_cache: dict[tuple[str, str], Course] = {}
    teacher_cache: dict[str, Teacher] = {}

    for entry in sessions.values():
        teacher_names = entry["teacher_names"]
        primary = teacher_names[0]
        teacher = teacher_cache.get(primary) or get_teacher(primary)
        teacher_cache[primary] = teacher
        # 合上教师也注册账号（同名只注册一次）
        for co_name in teacher_names[1:]:
            if co_name not in teacher_cache:
                teacher_cache[co_name] = get_teacher(co_name)

        # 补齐教室与时间段（供后续排课使用）
        get_classroom(entry)
        get_timeslot(entry)

        cache_key = (primary, entry["course"])
        course = course_cache.get(cache_key)
        if course is None:
            course = _ensure_course(
                db, cls, teacher, entry["course"], entry["class_no"],
                weekly_hours.get(cache_key, entry["end"] - entry["start"] + 1), term, stats,
                total_hours=entry.get("n2"),
                continuous_size=continuous_sizes.get(cache_key, 2),
                weeks_plan=weeks_plans.get(cache_key),
            )
            course_cache[cache_key] = course
        # 记录合上教师（同一门课多个时段可能各有合上，取并集）
        co_names = teacher_names[1:]
        if co_names:
            existing = (course.co_teachers or "").split("、") if course.co_teachers else []
            merged = [x for x in existing if x] + [x for x in co_names if x not in existing]
            course.co_teachers = "、".join(merged) if merged else None

    return {
        "class_code": class_code,
        "class_id": cls.id,
        "term": term,
        "total_entries": len(entries),
        "skipped": parsed["skipped"],
        **stats,
    }


def import_personal_timetable(db: Session, student, content: bytes, filename: str = "") -> dict:
    """导入学生个人课表 PDF：不生成课表，仅把课程与本班已有配课匹配并同步选课。

    匹配到的课程写入该生的选课关系，排课时据此确定该生课表；未匹配到的条目原样返回。
    """
    from app.timetable_pdf import PersonalTimetableError, parse_personal_timetable

    parsed = parse_personal_timetable(content, filename)
    if student.class_id is None:
        raise PersonalTimetableError("该学生尚未归属班级，请先在「班级管理」中设置班级")
    cls = db.get(Class, student.class_id)
    if cls is None:
        raise PersonalTimetableError("学生所属班级不存在，请先在「班级管理」中重新设置")

    class_courses = db.scalars(select(Course).where(Course.class_id == cls.id)).all()
    teacher_names = {t.id: t.name for t in db.scalars(select(Teacher)).all()}

    by_name: dict[str, list[Course]] = {}
    for course in class_courses:
        by_name.setdefault(course.name.strip(), []).append(course)

    matched: dict[int, Course] = {}
    unmatched: list[dict] = []
    seen_unmatched: set[tuple[str, str]] = set()

    for entry in parsed["entries"]:
        name = (entry.get("course") or "").strip()
        candidates = by_name.get(name, [])
        if parsed["term"]:
            same_term = [c for c in candidates if c.term == parsed["term"]]
            if same_term:
                candidates = same_term

        course = None
        if candidates:
            entry_teachers = {
                t.strip() for t in re.split(r"[,，、;；]", entry.get("teacher") or "") if t.strip()
            }
            for c in candidates:
                names = {teacher_names.get(c.teacher_id, "")}
                names.update(x.strip() for x in (c.co_teachers or "").split("、") if x.strip())
                if entry_teachers & names:
                    course = c
                    break
            if course is None:
                course = candidates[0]

        if course is None:
            key = (name, (entry.get("teacher") or "").strip())
            if key not in seen_unmatched:
                seen_unmatched.add(key)
                unmatched.append({"course": name, "teacher": key[1]})
            continue
        matched[course.id] = course

    # 用匹配结果覆盖该生的选课关系（与「选择我的课」同源）
    db.execute(delete(StudentEnrollment).where(StudentEnrollment.student_id == student.id))
    for cid in sorted(matched):
        db.add(StudentEnrollment(student_id=student.id, course_id=cid))

    return {
        "student": student.real_name,
        "student_no": parsed["student_no"],
        "term": parsed["term"],
        "class_name": cls.name,
        "total_entries": len(parsed["entries"]),
        "matched_courses": len(matched),
        "enrollments": len(matched),
        "unmatched": unmatched,
        "skipped": parsed["skipped"],
    }
