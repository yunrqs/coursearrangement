"""课表识别小程序：打印 PDF / Excel 课表中每一节课的关键字段。

用法（在 backend 目录下）：
    .venv/Scripts/python.exe scripts/parse_timetable.py "路径/课表.pdf"
    .venv/Scripts/python.exe scripts/parse_timetable.py "路径/课表.xls"

输出字段：星期、节次、周次、课程、教师、校区、场地、教学班。
只需改文件里的解析规则即可适配新的导出格式。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WEEK = "一二三四五六日"


def parse_pdf(path: str) -> list[dict]:
    from app.timetable_pdf import parse_personal_timetable

    with open(path, "rb") as f:
        parsed = parse_personal_timetable(f.read(), os.path.basename(path))
    rows = []
    for e in parsed["entries"]:
        rows.append({
            "day": e["day"], "start": e["start"], "end": e["end"],
            "weeks": e["weeks"], "course": e["course"],
            "teacher": e["teacher"], "campus": e["campus"],
            "room": e["room"], "class_no": e["class_no"],
        })
    return rows


def parse_excel(path: str) -> list[dict]:
    from app.class_timetable_import import parse_class_timetable

    with open(path, "rb") as f:
        parsed = parse_class_timetable(f.read(), os.path.basename(path))
    rows = []
    for e in parsed["entries"]:
        rows.append({
            "day": e["day"], "start": e["start"], "end": e["end"],
            "weeks": e["weeks"], "course": e["course"],
            "teacher": "、".join(e["teachers"]), "campus": e["campus"],
            "room": e["room"], "class_no": e["class_no"],
        })
    return rows


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    path = sys.argv[1]
    lower = path.lower()
    if lower.endswith(".pdf"):
        rows = parse_pdf(path)
    elif lower.endswith((".xls", ".xlsx")):
        rows = parse_excel(path)
    else:
        print("仅支持 .pdf / .xls / .xlsx")
        sys.exit(1)

    rows.sort(key=lambda r: (r["day"], r["start"]))
    print(f"共识别 {len(rows)} 节课\n")
    header = f"{'星期':<4}{'节次':<8}{'周次':<18}{'课程':<14}{'教师':<8}{'校区':<6}{'场地':<18}{'教学班'}"
    print(header)
    print("-" * 110)
    for r in rows:
        print(
            f"周{WEEK[r['day'] - 1]:<3}"
            f"{r['start']}-{r['end']}节{'':<3}"
            f"{r['weeks']:<18}"
            f"{r['course']:<14}"
            f"{r['teacher']:<8}"
            f"{r['campus']:<6}"
            f"{r['room']:<18}"
            f"{r['class_no']}"
        )


if __name__ == "__main__":
    main()
