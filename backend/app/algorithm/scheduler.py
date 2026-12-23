"""模拟退火排课算法核心实现。

问题定义
--------
给定课程集合（每门课包含教师、班级、周学时、教室类型需求及各类约束）、
教室集合、时间段集合，为每门课的每个「课时」分配一个 (时间段, 教室)，使得：

硬约束（必须满足，违反即产生冲突代价）：
  H1 教师冲突：同一教师同一时间段至多上一门课；
  H2 班级冲突：同一班级同一时间段至多上一门课；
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
    """一个课时的排课结果。"""
    course_id: int
    slot_id: int
    room_id: int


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
                if not self._find_continuous_block(course):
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

    def _feasible_slots(self, course: CourseInput) -> list[SlotInput]:
        """返回该课程可用的时间段（仅自身约束，不含与他课冲突）。"""
        result = []
        for s in self.slots:
            if not self._slot_usable(s):
                continue
            if s.slot_id in course.teacher_forbidden_slots:
                continue
            if s.slot_id in course.class_forbidden_slots:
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

    def _find_continuous_block(self, course: CourseInput) -> list[list[SlotInput]]:
        """为连堂课程寻找所有可行的连续时间段块。

        返回若干块，每块要么是「单个时段本身已覆盖 weekly_hours 节」（如 3 节连堂
        落在 3-5 节的时段），要么是节次首尾相接的多个时段。
        """
        slots = self._feasible_slots(course)
        need = course.weekly_hours
        blocks: list[list[SlotInput]] = []

        # 情况一：单个时段跨度已满足周节数，直接作为一块
        exact = [s for s in slots if s.end_period - s.start_period + 1 == need]
        covered = exact or [s for s in slots if s.end_period - s.start_period + 1 > need]
        blocks.extend([[s] for s in covered])

        # 情况二：多个相邻时段拼成所需节数
        by_day: dict[int, list[SlotInput]] = {}
        for s in slots:
            by_day.setdefault(s.day_of_week, []).append(s)

        for day, day_slots in by_day.items():
            day_slots.sort(key=lambda s: (s.start_period, s.end_period))
            for i in range(len(day_slots)):
                block = [day_slots[i]]
                for j in range(i + 1, len(day_slots)):
                    prev = block[-1]
                    cur = day_slots[j]
                    if cur.start_period <= prev.end_period:
                        continue  # 与已选时段重叠，跳过而不是中断
                    if cur.start_period != prev.end_period + 1:
                        break
                    block.append(cur)
                    if len(block) == need:
                        break
                if len(block) == need:
                    blocks.append(block)
        return blocks

    # ------------------------- 初始解 -------------------------

    def _build_initial_solution(self) -> list[Lesson]:
        lessons: list[Lesson] = []
        for course in self._schedulable_courses:
            rooms = self._feasible_rooms(course)
            room = self.random.choice(rooms)
            if course.need_continuous:
                blocks = self._find_continuous_block(course)
                block = self.random.choice(blocks)
                for slot in block:
                    lessons.append(
                        Lesson(course.course_id, slot.slot_id, room.room_id)
                    )
            elif course.need_fixed_time:
                feasible = self._feasible_slots(course)
                slot = self.random.choice(feasible)
                for _ in range(course.weekly_hours):
                    lessons.append(
                        Lesson(course.course_id, slot.slot_id, room.room_id)
                    )
            else:
                feasible = self._feasible_slots(course)
                for _ in range(course.weekly_hours):
                    slot = self.random.choice(feasible)
                    lessons.append(
                        Lesson(course.course_id, slot.slot_id, room.room_id)
                    )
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

        # ---- 硬约束 H1/H2/H3：教师、班级、教室冲突（二次遍历精确归属到课程） ----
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
                if ci.teacher_id == cj.teacher_id:
                    bump_hard(ci.course_id)
                    bump_hard(cj.course_id)
                if ci.class_id == cj.class_id:
                    bump_hard(ci.course_id)
                    bump_hard(cj.course_id)
                if li.room_id == lj.room_id:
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

        # ---- 硬约束 H7 连堂：同课程所有课时需同一天且连续 ----
        if self.switches.get("enable_continuous", True):
            lessons_by_course: dict[int, list[Lesson]] = {}
            for lesson in lessons:
                lessons_by_course.setdefault(lesson.course_id, []).append(lesson)
            for course in self._schedulable_courses:
                if not course.need_continuous:
                    continue
                cls = lessons_by_course.get(course.course_id, [])
                ordered = sorted(
                    cls, key=lambda l: (self._slot_by_id[l.slot_id].day_of_week,
                                        self._slot_by_id[l.slot_id].start_period)
                )
                if len(ordered) < 2:
                    continue
                days = {self._slot_by_id[l.slot_id].day_of_week for l in ordered}
                if len(days) != 1:
                    bump_hard(course.course_id)
                    continue
                for a, b in zip(ordered, ordered[1:]):
                    sa = self._slot_by_id[a.slot_id]
                    sb = self._slot_by_id[b.slot_id]
                    if sb.start_period != sa.end_period + 1:
                        bump_hard(course.course_id)
                        break

        # ---- 硬约束 H10 教师日/周课时上限 ----
        day_count: dict[tuple[int, int], int] = {}
        week_count: dict[int, int] = {}
        for lesson in lessons:
            course = self._course_by_id[lesson.course_id]
            if course.allow_conflict:
                continue
            slot = self._slot_by_id[lesson.slot_id]
            day_count[(course.teacher_id, slot.day_of_week)] = (
                day_count.get((course.teacher_id, slot.day_of_week), 0) + 1
            )
            week_count[course.teacher_id] = week_count.get(course.teacher_id, 0) + 1
        # 记录各教师是否超上限，超了则计到其课程
        day_over: set[int] = set()
        for (tid, _), cnt in day_count.items():
            limit = self._teacher_day_limit(tid)
            if limit is not None and cnt > limit:
                day_over.add(tid)
        week_over: set[int] = set()
        for tid, cnt in week_count.items():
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
        """两时间段是否重叠：同一天且节次区间相交。"""
        if a.day_of_week != b.day_of_week:
            return False
        return not (a.end_period <= b.start_period or b.end_period <= a.start_period)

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
        new = [Lesson(l.course_id, l.slot_id, l.room_id) for l in lessons]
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

        if course.need_continuous:
            if self.random.random() < 0.5:
                blocks = self._find_continuous_block(course)
                if not blocks:
                    return new
                block = self.random.choice(blocks)
                for i, slot in zip(idxs, block):
                    new[i].slot_id = slot.slot_id
            else:
                rooms = self._feasible_rooms(course)
                if not rooms:
                    return new
                room = self.random.choice(rooms)
                for i in idxs:
                    new[i].room_id = room.room_id
            return new

        # 普通课程
        idx = self.random.choice(idxs)
        if self.random.random() < 0.5:
            feasible = self._feasible_slots(course)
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

        temperature = self.initial_temp
        for _ in range(self.max_iterations):
            if temperature < 1e-3:
                break
            candidate = self._neighbor(current)
            candidate_cost = self.cost(candidate)
            delta = candidate_cost - current_cost

            if delta < 0 or self.random.random() < math.exp(-delta / temperature):
                current = candidate
                current_cost = candidate_cost
                if current_cost < best_cost:
                    best = current
                    best_cost = current_cost

            temperature *= self.cooling_rate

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
