"""模拟退火排课算法核心实现。

问题定义
--------
给定课程集合（每门课包含教师、班级、周学时、教室类型需求及各类约束）、
教室集合、时间段集合，为每门课的每个「课时」分配一个 (时间段, 教室)，使得：

硬约束（必须满足，违反即产生冲突代价）：
  H1 教师冲突：同一教师同一时间段至多上一门课；
  H3 教室冲突：同一教室同一时间段至多被一门课占用；
  H4 教室容量：教室座位数不小于班级人数；
  H5 教室类型：特殊教室（机房、实验室等）类型必须匹配课程需求；
  H6 固定时间：指定固定时间的课程必须落在对应节次；
  H7 连堂：需连排的课程，课时必须连续且同一天；
  H8 教师禁排时间：不得排在教师禁排时段；
  H9 班级禁排时间：不得排在班级禁排时段；
  H10 教师日课时上限：教师单日课时数不超过上限；
  H11 可排时间片：仅使用系统配置的有效教学时间片（含周末开关）。

软约束（尽量满足，违反产生较小代价）：
  S1 教室就近：优先安排同校区、同学院教室；
  S2 容量匹配：优先座位数与人数接近的教室；
  S3 教师时间偏好：尽量满足教师偏好时段（模型暂未存偏好字段，预留）；
  S4 班级课时均衡：班级课时尽量分散到不同天。

代价函数（目标：最小化）
  Cost = Σ hard_conflict_weight * 硬冲突数 + Σ soft_weight * 软冲突数

模拟退火流程
  T = T0；重复直到温度低于阈值或达到最大迭代次数：
    1. 生成当前解的邻域（随机改一个课时的 时间段 或 教室）；
    2. 计算 ΔCost；
    3. 若 ΔCost < 0 接受，否则以概率 exp(-ΔCost / T) 接受（Metropolis 准则）；
    4. T *= cooling_rate。
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field


# ------------------------- 输入数据结构 -------------------------

@dataclass
class CourseInput:
    course_id: int
    teacher_id: int
    class_id: int
    student_count: int
    weekly_hours: int
    need_room_type: str | None = None  # 课程要求的教室类型，空则不限制

    # 优先级（数值越大越优先）
    priority_level: int = 0
    # 连堂约束（H7）
    need_continuous: bool = False
    continuous_size: int = 2
    # 固定时间约束（H6）
    need_fixed_time: bool = False
    fixed_weekday: int | None = None  # 1=周一 ... 7=周日
    fixed_period: int | None = None  # 固定起始节次
    # 固定教室约束
    need_fixed_room: bool = False
    fixed_room_id: int | None = None
    # 是否允许冲突（特殊课程可放开硬约束）
    allow_conflict: bool = False

    # 教师侧约束
    teacher_max_day_hours: int | None = None
    teacher_max_week_hours: int | None = None
    teacher_forbidden_slots: set[int] = field(default_factory=set)
    # 班级侧约束
    class_forbidden_slots: set[int] = field(default_factory=set)
    # 选这门课的学生集合（用于学生冲突判定与按学生排课）
    student_ids: set[int] = field(default_factory=set)
    # 总学时（学期总量，排到该学时后不再排这门课）
    total_hours: int | None = None
    # 周次计划：来自课表导入的每次课节次跨度与上课周次，如 [{"span": 2, "weeks": "1-13,15-17"}]
    weeks_plan: list[dict] = field(default_factory=list)
    # 组织归属（用于就近软约束）
    campus_id: int | None = None
    college_id: int | None = None


@dataclass
class RoomInput:
    room_id: int
    capacity: int
    room_type: str = "普通"
    campus_id: int | None = None
    college_id: int | None = None


@dataclass
class SlotInput:
    slot_id: int
    day_of_week: int  # 1=周一 ... 7=周日
    start_period: int
    end_period: int
    is_teaching: bool = True  # 是否为可排教学时间片（H11）


# ------------------------- 解结构 -------------------------

@dataclass
class Lesson:
    """一个课时的排课结果。weeks 为上课周次（空表示每周都上）。"""
    course_id: int
    slot_id: int
    room_id: int
    weeks: str | None = None


# ------------------------- 周次工具 -------------------------

def parse_weeks(raw: str | None, max_week: int | None = None) -> list[int] | None:
    """解析周次字符串（如 "1-13,15-17"、"7-9单"）为有序周次列表；空返回 None（全部周）。"""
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
            if max_week is not None and w > max_week:
                continue
            weeks.add(w)
    return sorted(weeks) if weeks else None


def format_weeks(weeks: list[int]) -> str:
    """把有序周次列表压缩成 "1-5,7-16" 形式。"""
    if not weeks:
        return ""
    parts: list[str] = []
    start = prev = weeks[0]
    for w in weeks[1:]:
        if w == prev + 1:
            prev = w
            continue
        parts.append(str(start) if start == prev else f"{start}-{prev}")
        start = prev = w
    parts.append(str(start) if start == prev else f"{start}-{prev}")
    return ",".join(parts)


def weeks_overlap(a: str | None, b: str | None, max_week: int = 17) -> bool:
    """两个周次字符串是否有交集（空表示全部周）。"""
    sa = parse_weeks(a, max_week)
    sb = parse_weeks(b, max_week)
    if sa is None or sb is None:
        return True
    return bool(set(sa) & set(sb))


# ------------------------- 排课器 -------------------------

class SimulatedAnnealingScheduler:
    """模拟退火排课器。

    rules/switches 为排课规则与功能开关（来自系统配置），用于开关约束与默认上限。
    """

    HARD_WEIGHT = 100.0
    SOFT_WEIGHT = 1.0

    def __init__(
        self,
        courses: list[CourseInput],
        rooms: list[RoomInput],
        slots: list[SlotInput],
        initial_temp: float = 1000.0,
        cooling_rate: float = 0.98,
        max_iterations: int = 5000,
        seed: int | None = 42,
        rules: dict | None = None,
        switches: dict | None = None,
    ):
        self.courses = courses
        self.rooms = rooms
        self.slots = slots
        self.initial_temp = initial_temp
        self.cooling_rate = cooling_rate
        self.max_iterations = max_iterations
        self.random = random.Random(seed)

        self.rules = rules or {}
        self.switches = switches or {}

        self._room_by_id = {r.room_id: r for r in rooms}
        self._slot_by_id = {s.slot_id: s for s in slots}
        self._course_by_id = {c.course_id: c for c in courses}

        # 默认日/周课时上限（来自排课规则）
        self._default_max_day_hours = int(self.rules.get("default_max_day_hours", 6))
        self._default_max_week_hours = int(self.rules.get("default_max_week_hours", 20))
        # 学期周数（最多排到第几周）
        try:
            self._semester_weeks = int(self.rules.get("semester_weeks") or 17)
        except (TypeError, ValueError):
            self._semester_weeks = 17
        if self._semester_weeks < 1:
            self._semester_weeks = 17
        self._allow_weekend = bool(self.rules.get("allow_weekend", False))

        # 预检：把「自身约束就无法满足」的课程标记为不可排，并记录原因
        self._unschedulable: dict[int, str] = self._prescreen()

        # 参与排课的课程（排除不可排）
        self._schedulable_courses = [
            c for c in courses if c.course_id not in self._unschedulable
        ]

        # 展开为课时列表
        self._lessons: list[Lesson] = self._build_initial_solution()

    # ------------------------- 可排性预检 -------------------------

    def _prescreen(self) -> dict[int, str]:
        """对每门课做单课程自身约束的可行性预检，返回 {course_id: reason}。"""
        result: dict[int, str] = {}
        for course in self.courses:
            if course.allow_conflict:
                continue
            if not self._feasible_rooms(course):
                result[course.course_id] = "NO_SUITABLE_ROOM"
                continue
            if course.need_continuous:
                spans = {int(p.get("span") or course.continuous_size or 1) for p in (course.weeks_plan or [])}
                if not spans:
                    spans = {course.continuous_size or 1}
                feasible = self._feasible_slots(course)
                if not any((s.end_period - s.start_period + 1) in spans for s in feasible):
                    result[course.course_id] = "NO_CONTINUOUS_SLOT"
                    continue
            else:
                if not self._feasible_slots(course):
                    result[course.course_id] = self._no_slot_reason(course)
        return result

    def _no_slot_reason(self, course: CourseInput) -> str:
        if course.need_fixed_time:
            return "FIXED_TIME_UNSATISFIABLE"
        if not self._allow_weekend and any(
            s.day_of_week in (6, 7) for s in self.slots
        ):
            # 存在周末时间片但被关闭，若可用片全在周末则提示周末开关导致
            teaching = [s for s in self.slots if self._slot_usable(s)]
            if not teaching:
                return "NO_TEACHING_SLOT"
        return "FORBIDDEN_SLOT"

    def _slot_usable(self, s: SlotInput) -> bool:
        """时间段本身是否可用（教学片 + 周末开关）。"""
        if not s.is_teaching:
            return False
        if not self._allow_weekend and s.day_of_week in (6, 7):
            return False
        return True

    def _feasible_slots(self, course: CourseInput, span: int | None = None) -> list[SlotInput]:
        """返回该课程可用的时间段（仅自身约束，不含与他课冲突）。"""
        result = []
        for s in self.slots:
            if not self._slot_usable(s):
                continue
            if s.slot_id in course.teacher_forbidden_slots:
                continue
            if s.slot_id in course.class_forbidden_slots:
                continue
            # 指定了连堂节数时，时间段跨度必须等于该节数
            if span is not None and (s.end_period - s.start_period + 1) != span:
                continue
            if course.need_fixed_time:
                if s.day_of_week != course.fixed_weekday:
                    continue
                if course.fixed_period is not None and not (
                    s.start_period <= course.fixed_period <= s.end_period
                ):
                    continue
            result.append(s)
        return result

    def _feasible_rooms(self, course: CourseInput) -> list[RoomInput]:
        result = []
        for r in self.rooms:
            if r.capacity < course.student_count:
                continue
            if course.need_room_type and r.room_type != course.need_room_type:
                continue
            if course.need_fixed_room:
                if r.room_id != course.fixed_room_id:
                    continue
            result.append(r)
        return result

    def _session_count(self, course: CourseInput) -> int:
        """每周需要排的课次数。

        连堂课程每次课占用 continuous_size 个节次，按 weekly_hours / continuous_size
        向上取整；非连堂课程每次课 1 节，即 weekly_hours 次。
        """
        if course.need_continuous and course.continuous_size > 0:
            return max(1, math.ceil(course.weekly_hours / course.continuous_size))
        return max(1, course.weekly_hours)

    def _session_plan(self, course: CourseInput) -> list[dict]:
        """按周次计划与总学时预算生成该课程要排的每次课（span + weeks）。

        累计学时（节次跨度 × 周数）达到总学时后不再安排更多课次。
        """
        all_weeks = list(range(1, self._semester_weeks + 1))
        budget = course.total_hours or 0
        acc = 0
        plan: list[dict] = []
        entries = course.weeks_plan or []
        if not entries:
            # 没有周次计划时兜底：按每周节数折算，默认整学期
            span = course.continuous_size or 1
            entries = [
                {"span": span, "weeks": format_weeks(all_weeks)}
                for _ in range(self._session_count(course))
            ]
        for item in entries:
            span = int(item.get("span") or course.continuous_size or 1)
            weeks = parse_weeks(item.get("weeks") or "", self._semester_weeks)
            if weeks is None:
                weeks = list(all_weeks)
            if budget:
                remaining = budget - acc
                if remaining < span:
                    break
                max_sessions = remaining // span
                if len(weeks) > max_sessions:
                    weeks = weeks[:max_sessions]
            if not weeks:
                continue
            plan.append({"span": span, "weeks": format_weeks(weeks)})
            acc += span * len(weeks)
        return plan

    # ------------------------- 初始解 -------------------------

    def _has_conflict(
        self, lessons: list[Lesson], course: CourseInput, slot: SlotInput,
        room: RoomInput, weeks: str | None,
    ) -> bool:
        """把课程排到 (slot, room, weeks) 是否会与已排课时冲突（教师/教室/学生/自身重叠）。"""
        for l in lessons:
            other = self._course_by_id[l.course_id]
            s = self._slot_by_id[l.slot_id]
            if not self._slots_overlap(slot, s):
                continue
            if not weeks_overlap(weeks, l.weeks, self._semester_weeks):
                continue
            if other.course_id == course.course_id:
                return True  # 同一门课两次课不能重叠
            if course.allow_conflict or other.allow_conflict:
                continue
            if other.teacher_id == course.teacher_id:
                return True
            if l.room_id == room.room_id:
                return True
            if course.student_ids and other.student_ids and (course.student_ids & other.student_ids):
                return True
        return False

    def _build_initial_solution(self) -> list[Lesson]:
        """按课程顺序（由接口层按学生逐个排序传入）贪心排课，尽量避免冲突。"""
        lessons: list[Lesson] = []
        for course in self._schedulable_courses:
            rooms = self._feasible_rooms(course)
            base_slots = self._feasible_slots(course)
            if not rooms or not base_slots:
                continue
            for session in self._session_plan(course):
                span = session["span"]
                weeks = session["weeks"]
                feasible = [s for s in base_slots if (s.end_period - s.start_period + 1) == span]
                if not feasible:
                    continue
                chosen: tuple[SlotInput, RoomInput] | None = None
                # 穷举可行 (时间段, 教室)，优先选与已排课不冲突的组合
                for slot in self.random.sample(feasible, len(feasible)):
                    for room in self.random.sample(rooms, len(rooms)):
                        if not self._has_conflict(lessons, course, slot, room, weeks):
                            chosen = (slot, room)
                            break
                    if chosen:
                        break
                if chosen is None:
                    chosen = (self.random.choice(feasible), self.random.choice(rooms))
                slot, room = chosen
                lessons.append(Lesson(course.course_id, slot.slot_id, room.room_id, weeks))
        return lessons

    # ------------------------- 约束判定 -------------------------

    def _evaluate(self, lessons: list[Lesson]) -> tuple[int, int, dict[int, int]]:
        """返回 (硬冲突数, 软冲突数, {course_id: 该课程硬冲突数})。"""
        hard = 0
        soft = 0
        course_hard: dict[int, int] = {c.course_id: 0 for c in self._schedulable_courses}

        def bump_hard(course_id: int):
            nonlocal hard
            hard += 1
            course_hard[course_id] = course_hard.get(course_id, 0) + 1

        n = len(lessons)

        # ---- 硬约束 H1/H3：教师、教室冲突（二次遍历精确归属到课程） ----
        for i in range(n):
            for j in range(i + 1, n):
                li, lj = lessons[i], lessons[j]
                ci = self._course_by_id[li.course_id]
                cj = self._course_by_id[lj.course_id]
                if ci.allow_conflict or cj.allow_conflict:
                    continue
                si = self._slot_by_id[li.slot_id]
                sj = self._slot_by_id[lj.slot_id]
                if not self._slots_overlap(si, sj):
                    continue
                # 周次不重叠（例如一门课只上前半学期）不算冲突
                if not weeks_overlap(li.weeks, lj.weeks, self._semester_weeks):
                    continue
                if ci.teacher_id == cj.teacher_id:
                    bump_hard(ci.course_id)
                    bump_hard(cj.course_id)
                if li.room_id == lj.room_id:
                    bump_hard(ci.course_id)
                    bump_hard(cj.course_id)
                # 学生冲突：同一学生选的两门课时间重叠
                if ci.student_ids and cj.student_ids and (ci.student_ids & cj.student_ids):
                    bump_hard(ci.course_id)
                    bump_hard(cj.course_id)

        # ---- 硬约束 H4/H5/H6/H8/H9/H11：单课时级 ----
        for lesson in lessons:
            course = self._course_by_id[lesson.course_id]
            if course.allow_conflict:
                continue
            slot = self._slot_by_id[lesson.slot_id]
            room = self._room_by_id[lesson.room_id]

            # H4 容量
            if room.capacity < course.student_count:
                bump_hard(course.course_id)
            # H5 类型
            if course.need_room_type and room.room_type != course.need_room_type:
                bump_hard(course.course_id)
            # H6 固定时间
            if course.need_fixed_time:
                if slot.day_of_week != course.fixed_weekday:
                    bump_hard(course.course_id)
                elif course.fixed_period is not None and not (
                    slot.start_period <= course.fixed_period <= slot.end_period
                ):
                    bump_hard(course.course_id)
            # H8 教师禁排
            if slot.slot_id in course.teacher_forbidden_slots:
                bump_hard(course.course_id)
            # H9 班级禁排
            if slot.slot_id in course.class_forbidden_slots:
                bump_hard(course.course_id)
            # H11 可排时间片
            if not self._slot_usable(slot):
                bump_hard(course.course_id)

            # ---- 软约束 S1/S2 ----
            # S1 就近：教室与课程同校区/同学院
            if course.campus_id and room.campus_id and course.campus_id != room.campus_id:
                soft += 1
            if course.college_id and room.college_id and course.college_id != room.college_id:
                soft += 1
            # S2 容量匹配：空位过多视为不够匹配
            if room.capacity - course.student_count > 20:
                soft += 1

        # ---- 硬约束 H7 连堂：每次课所占时间段的节数必须等于该课次计划的连堂节数 ----
        if self.switches.get("enable_continuous", True):
            for lesson in lessons:
                course = self._course_by_id[lesson.course_id]
                if not course.need_continuous or course.allow_conflict:
                    continue
                slot = self._slot_by_id[lesson.slot_id]
                span = slot.end_period - slot.start_period + 1
                allowed = {
                    int(p.get("span") or course.continuous_size or 1)
                    for p in (course.weeks_plan or [])
                }
                if not allowed:
                    allowed = {course.continuous_size}
                if span not in allowed:
                    bump_hard(course.course_id)

        # ---- 硬约束 H10 教师日/周课时上限（按周计算，只统计该周实际上的课） ----
        day_count: dict[tuple[int, int, int], int] = {}
        week_count: dict[tuple[int, int], int] = {}
        all_weeks = list(range(1, self._semester_weeks + 1))
        for lesson in lessons:
            course = self._course_by_id[lesson.course_id]
            if course.allow_conflict:
                continue
            slot = self._slot_by_id[lesson.slot_id]
            span = slot.end_period - slot.start_period + 1
            wset = parse_weeks(lesson.weeks, self._semester_weeks) or all_weeks
            for w in wset:
                day_count[(course.teacher_id, slot.day_of_week, w)] = (
                    day_count.get((course.teacher_id, slot.day_of_week, w), 0) + span
                )
                week_count[(course.teacher_id, w)] = (
                    week_count.get((course.teacher_id, w), 0) + span
                )
        # 记录各教师是否超上限，超了则计到其课程
        day_over: set[int] = set()
        for (tid, _day, _w), cnt in day_count.items():
            limit = self._teacher_day_limit(tid)
            if limit is not None and cnt > limit:
                day_over.add(tid)
        week_over: set[int] = set()
        for (tid, _w), cnt in week_count.items():
            limit = self._teacher_week_limit(tid)
            if limit is not None and cnt > limit:
                week_over.add(tid)
        if day_over or week_over:
            for lesson in lessons:
                course = self._course_by_id[lesson.course_id]
                if course.allow_conflict:
                    continue
                if course.teacher_id in day_over:
                    bump_hard(course.course_id)
                if course.teacher_id in week_over:
                    bump_hard(course.course_id)

        # ---- 软约束 S4 班级课时均衡：同一天课时过多 ----
        class_day: dict[tuple[int, int], int] = {}
        for lesson in lessons:
            course = self._course_by_id[lesson.course_id]
            slot = self._slot_by_id[lesson.slot_id]
            class_day[(course.class_id, slot.day_of_week)] = (
                class_day.get((course.class_id, slot.day_of_week), 0) + 1
            )
        for cnt in class_day.values():
            if cnt > 1:
                soft += (cnt - 1)

        return hard, soft, course_hard

    def _teacher_day_limit(self, teacher_id: int) -> int | None:
        for c in self._schedulable_courses:
            if c.teacher_id == teacher_id and c.teacher_max_day_hours is not None:
                return c.teacher_max_day_hours
        return self._default_max_day_hours

    def _teacher_week_limit(self, teacher_id: int) -> int | None:
        for c in self._schedulable_courses:
            if c.teacher_id == teacher_id and c.teacher_max_week_hours is not None:
                return c.teacher_max_week_hours
        return self._default_max_week_hours

    @staticmethod
    def _slots_overlap(a: SlotInput, b: SlotInput) -> bool:
        """两时间段是否重叠：同一天且节次区间相交（节次端点含边界）。"""
        if a.day_of_week != b.day_of_week:
            return False
        return not (a.end_period < b.start_period or b.end_period < a.start_period)

    def cost(self, lessons: list[Lesson] | None = None) -> float:
        """计算当前（或指定）解的代价。"""
        lessons = lessons if lessons is not None else self._lessons
        hard, soft, _ = self._evaluate(lessons)
        return hard * self.HARD_WEIGHT + soft * self.SOFT_WEIGHT

    # ------------------------- 邻域 -------------------------

    def _neighbor(self, lessons: list[Lesson]) -> list[Lesson]:
        """生成邻域解。

        - 固定时间课程：仅换教室；
        - 连堂课程：整体平移（换一个连续块）或换教室；
        - 普通课程：换时间段或换教室（各 50%）。
        """
        new = [Lesson(l.course_id, l.slot_id, l.room_id, l.weeks) for l in lessons]
        # 按课程分组课时下标
        idx_by_course: dict[int, list[int]] = {}
        for i, l in enumerate(new):
            idx_by_course.setdefault(l.course_id, []).append(i)

        course_ids = list(idx_by_course.keys())
        if not course_ids:
            return new
        course_id = self.random.choice(course_ids)
        course = self._course_by_id[course_id]
        idxs = idx_by_course[course_id]

        if course.allow_conflict:
            return new

        if course.need_fixed_time:
            rooms = self._feasible_rooms(course)
            if not rooms:
                return new
            for i in idxs:
                new[i].room_id = self.random.choice(rooms).room_id
            return new

        # 普通课程与连堂课程：换一次课的时间段或教室
        # 连堂课程换时间段时，保持与当前课次相同的节次跨度
        idx = self.random.choice(idxs)
        if self.random.random() < 0.5:
            cur_slot = self._slot_by_id[new[idx].slot_id]
            cur_span = cur_slot.end_period - cur_slot.start_period + 1
            feasible = [
                s for s in self._feasible_slots(course)
                if (s.end_period - s.start_period + 1) == cur_span
            ]
            if not feasible:
                return new
            new[idx].slot_id = self.random.choice(feasible).slot_id
        else:
            rooms = self._feasible_rooms(course)
            if not rooms:
                return new
            new[idx].room_id = self.random.choice(rooms).room_id
        return new

    # ------------------------- 主循环 -------------------------

    def run(self) -> list[Lesson]:
        """执行模拟退火，返回最终解（课时列表）。"""
        current = self._lessons
        current_cost = self.cost(current)
        best = current
        best_cost = current_cost

        iterations = max(1, int(self.max_iterations))
        min_temp = 1e-3
        ratio = (min_temp / max(self.initial_temp, 1e-9)) ** (1.0 / iterations)
        temperature = self.initial_temp
        for _ in range(iterations):
            candidate = self._neighbor(current)
            candidate_cost = self.cost(candidate)
            delta = candidate_cost - current_cost

            if delta < 0 or self.random.random() < math.exp(-delta / max(temperature, 1e-9)):
                current = candidate
                current_cost = candidate_cost
                if current_cost < best_cost:
                    best = current
                    best_cost = current_cost

            temperature *= ratio

        self._lessons = best
        return best

    @property
    def best_cost(self) -> float:
        return self.cost(self._lessons)

    # ------------------------- 结果摘要 -------------------------

    def summary(self) -> dict:
        """返回排课结果摘要：总数、成功数、冲突数、未排数及原因。"""
        _, _, course_hard = self._evaluate(self._lessons)

        total = len(self.courses)
        unscheduled: list[dict] = []
        for cid, reason in self._unschedulable.items():
            unscheduled.append({"course_id": cid, "reason": reason})

        scheduled = 0
        conflicts = 0
        tasks: list[dict] = [
            {"course_id": cid, "status": reason} for cid, reason in self._unschedulable.items()
        ]
        for course in self._schedulable_courses:
            if course_hard.get(course.course_id, 0) > 0:
                conflicts += 1
                unscheduled.append({"course_id": course.course_id, "reason": "CONFLICT"})
                tasks.append({"course_id": course.course_id, "status": "CONFLICT"})
            else:
                scheduled += 1
                tasks.append({"course_id": course.course_id, "status": "SCHEDULED"})

        success_rate = round(scheduled / total, 4) if total else 0.0
        return {
            "total_tasks": total,
            "scheduled": scheduled,
            "conflicts": conflicts,
            "unscheduled": len(unscheduled),
            "success_rate": success_rate,
            "unscheduled_reasons": unscheduled,
            "best_cost": round(self.best_cost, 2),
            "tasks": tasks,
        }
