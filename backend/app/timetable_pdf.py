"""个人课表（教务系统导出 PDF）解析。

文件结构
--------
页眉：`孙恒全课表` / `2026-2027学年第1学期 学号：24050133`
表格：时间段 | 节次 | 星期一 ... 星期日

每个格子里可能有多门课，按“课程名 + (起-止节)周次/校区:…/场地:…/教师:…/教学班:…/…”排布，
PDF 换行会把字段切断（如 `场\n地:第7教研楼`），解析时按行结构还原条目再合并。
"""
from __future__ import annotations

import re
from io import BytesIO

DAY_LABELS = {
    "星期一": 1, "星期二": 2, "星期三": 3, "星期四": 4,
    "星期五": 5, "星期六": 6, "星期日": 7,
}

TERM_RE = re.compile(r"(\d{4}-\d{4})\s*学年第\s*([12])\s*学期")
NAME_RE = re.compile(r"^(.+?)课表")
STUDENT_NO_RE = re.compile(r"学号[:：]\s*([A-Za-z0-9]+)")
SPEC_START_RE = re.compile(r"^\(\d+-\d+节\)")
ENTRY_RE = re.compile(r"^(?P<course>.+?)\((?P<start>\d+)-(?P<end>\d+)节\)(?P<rest>.*)$")


class PersonalTimetableError(ValueError):
    """个人课表文件无法解析。"""


def _field(rest: str, label: str) -> str:
    m = re.search(label + r"[:：]([^/]*)", rest)
    return (m.group(1) if m else "").strip()


def _is_name_line(line: str) -> bool:
    """课程名可能被 PDF 折成多行，这类行不含字段冒号、斜杠，也不是纯数字。"""
    return (
        ":" not in line
        and "：" not in line
        and "/" not in line
        and not SPEC_START_RE.match(line)
        and not re.match(r"^[\d.]+$", line)
    )


def _split_cell(text: str) -> list[str]:
    """把一个格子切成多个条目：以“(x-y节)”为锚点，其上方连续的课程名行一并归入该条目。"""
    lines = [line.strip() for line in (text or "").split("\n") if line.strip()]
    spec_idxs = [i for i, line in enumerate(lines) if SPEC_START_RE.match(line)]
    if not spec_idxs:
        return []

    starts: list[int] = []
    for i in spec_idxs:
        start = i - 1
        while start - 1 >= 0 and _is_name_line(lines[start - 1]):
            start -= 1
        starts.append(max(0, start))

    pieces: list[str] = []
    for k, start in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(lines)
        piece = "".join(lines[start:end]).strip()
        if piece:
            pieces.append(piece)
    return pieces


def _parse_entry(text: str, day: int) -> dict | None:
    m = ENTRY_RE.match(text)
    if not m:
        return None
    rest = m.group("rest")
    weeks = rest.split("/", 1)[0] if "/" in rest else ""
    class_no = _field(rest, "教学班")
    if ")-" in class_no:
        class_no = class_no.split(")-", 1)[1]
    weekly = _field(rest, "周学时")
    try:
        weekly_hours = int(float(weekly)) if weekly else 0
    except ValueError:
        weekly_hours = 0
    start = int(m.group("start"))
    end = int(m.group("end"))
    if end < start:
        start, end = end, start
    return {
        "day": day,
        "start": start,
        "end": end,
        "course": m.group("course").strip(),
        "weeks": weeks,
        "campus": _field(rest, "校区"),
        "room": _field(rest, "场地"),
        "teacher": _field(rest, "教师"),
        "class_no": class_no.strip(),
        "class_codes": [x for x in _field(rest, "教学班组成").split(";") if x],
        "weekly_hours": weekly_hours or (end - start + 1),
        "credit": _field(rest, "学分"),
        "raw": text,
    }


def parse_personal_timetable(content: bytes, filename: str = "") -> dict:
    """解析个人课表 PDF，返回 {姓名, 学号, 学期, 条目列表, 跳过的格子}。"""
    try:
        import pdfplumber
    except ImportError as exc:
        raise PersonalTimetableError("缺少 pdfplumber 依赖，无法解析 PDF") from exc

    try:
        pdf = pdfplumber.open(BytesIO(content))
    except Exception as exc:
        raise PersonalTimetableError("无法解析 PDF 文件") from exc

    name = ""
    student_no = ""
    term = ""
    entries: list[dict] = []
    skipped: list[str] = []

    with pdf:
        header_days: dict[int, int] = {}
        for page in pdf.pages:
            for table in page.extract_tables():
                for row in table:
                    if not row:
                        continue
                    cells = [(c or "").replace("\n", "") for c in row]
                    joined = "".join(cells)

                    if not term:
                        m = TERM_RE.search(joined)
                        if m:
                            term = f"{m.group(1)}-{m.group(2)}"
                    if not student_no:
                        m = STUDENT_NO_RE.search(joined)
                        if m:
                            student_no = m.group(1)
                    if not name:
                        m = NAME_RE.search(cells[0] if cells else "")
                        if m and "课表" not in m.group(1):
                            name = m.group(1).strip()

                    found_days = {}
                    for idx, cell in enumerate(cells):
                        for label, day in DAY_LABELS.items():
                            if label in cell:
                                found_days[idx] = day
                    if found_days:
                        header_days = found_days
                        continue
                    if not header_days:
                        continue

                    for idx, day in header_days.items():
                        if idx >= len(row):
                            continue
                        text = row[idx] or ""
                        if not text.strip():
                            continue
                        for piece in _split_cell(text):
                            entry = _parse_entry(piece, day)
                            if entry is None:
                                skipped.append(piece[:60])
                            else:
                                entries.append(entry)

    if not entries:
        raise PersonalTimetableError("未解析到任何课程，请确认是教务系统导出的个人课表 PDF")

    return {
        "name": name,
        "student_no": student_no,
        "term": term,
        "entries": entries,
        "skipped": skipped,
    }
