"""模拟退火排课算法核心实现。

问题定义
--------
给定课程集合（每门课包含教师、班级、周学时、教室类型需求）、教室集合、
时间段集合，为每门课的每个「课时」分配一个 (时间段, 教室)，使得：

硬约束（必须满足，违反即产生冲突代价）：
  H1 同一教师同一时间段至多上一门课；
  H2 同一班级同一时间段至多上一门课；
  H3 同一教室同一时间段至多被一门课占用；
  H4 教室容量须不小于班级人数；
  H5 教室类型须匹配课程需求。

软约束（尽量满足，违反产生较小代价）：
  S1 教师时间偏好（本骨架预留接口）。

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
from dataclasses import dataclass


# ------------------------- 输入数据结构 -------------------------

@dataclass
class CourseInput:
    course_id: int
    teacher_id: int
    class_id: int
    student_count: int
    weekly_hours: int
    need_room_type: str | None = None  # 课程要求的教室类型，空则不限制


@dataclass
class RoomInput:
    room_id: int
    capacity: int
    room_type: str = "普通"


@dataclass
class SlotInput:
    slot_id: int
    day_of_week: int  # 1=周一 ... 7=周日
    start_period: int
    end_period: int


# ------------------------- 解结构 -------------------------

@dataclass
class Lesson:
    """一个课时的排课结果。"""
    course_id: int
    slot_id: int
    room_id: int


# ------------------------- 排课器 -------------------------

class SimulatedAnnealingScheduler:
    """模拟退火排课器。"""

    def __init__(
        self,
        courses: list[CourseInput],
        rooms: list[RoomInput],
        slots: list[SlotInput],
        initial_temp: float = 1000.0,
        cooling_rate: float = 0.98,
        max_iterations: int = 5000,
        seed: int | None = 42,
    ):
        self.courses = courses
        self.rooms = rooms
        self.slots = slots
        self.initial_temp = initial_temp
        self.cooling_rate = cooling_rate
        self.max_iterations = max_iterations
        self.random = random.Random(seed)

        self._room_by_id = {r.room_id: r for r in rooms}
        self._slot_by_id = {s.slot_id: s for s in slots}
        self._course_by_id = {c.course_id: c for c in courses}

        # 展开为课时列表：每门课 weekly_hours 个课时
        self._lessons: list[Lesson] = self._build_initial_solution()

    # ------------------------- 初始解 -------------------------

    def _build_initial_solution(self) -> list[Lesson]:
        lessons: list[Lesson] = []
        for course in self.courses:
            for _ in range(course.weekly_hours):
                lessons.append(
                    Lesson(
                        course_id=course.course_id,
                        slot_id=self.random.choice(self.slots).slot_id,
                        room_id=self.random.choice(self.rooms).room_id,
                    )
                )
        return lessons

    # ------------------------- 约束判定 -------------------------

    @staticmethod
    def _slots_overlap(a: SlotInput, b: SlotInput) -> bool:
        """两时间段是否重叠：同一天且节次区间相交。"""
        if a.day_of_week != b.day_of_week:
            return False
        return not (a.end_period <= b.start_period or b.end_period <= a.start_period)

    def cost(self, lessons: list[Lesson] | None = None) -> float:
        """计算当前（或指定）解的代价。"""
        lessons = lessons if lessons is not None else self._lessons
        hard_conflicts = 0
        soft_conflicts = 0

        # 硬冲突 H1/H2/H3：教师、班级、教室在同一时间段重复
        n = len(lessons)
        for i in range(n):
            for j in range(i + 1, n):
                li, lj = lessons[i], lessons[j]
                si = self._slot_by_id[li.slot_id]
                sj = self._slot_by_id[lj.slot_id]
                if not self._slots_overlap(si, sj):
                    continue
                ci = self._course_by_id[li.course_id]
                cj = self._course_by_id[lj.course_id]
                if ci.teacher_id == cj.teacher_id:
                    hard_conflicts += 1
                if ci.class_id == cj.class_id:
                    hard_conflicts += 1
                if li.room_id == lj.room_id:
                    hard_conflicts += 1

        # 硬冲突 H4/H5：教室容量与类型
        for lesson in lessons:
            course = self._course_by_id[lesson.course_id]
            room = self._room_by_id[lesson.room_id]
            if room.capacity < course.student_count:
                hard_conflicts += 1
            if course.need_room_type and room.room_type != course.need_room_type:
                hard_conflicts += 1

        # 软约束权重（硬冲突远重于软冲突）
        return hard_conflicts * 100.0 + soft_conflicts * 1.0

    # ------------------------- 邻域 -------------------------

    def _neighbor(self, lessons: list[Lesson]) -> list[Lesson]:
        """生成邻域解：随机改一个课时的 时间段 或 教室。"""
        new = [Lesson(l.course_id, l.slot_id, l.room_id) for l in lessons]
        idx = self.random.randrange(len(new))
        if self.random.random() < 0.5:
            new[idx].slot_id = self.random.choice(self.slots).slot_id
        else:
            new[idx].room_id = self.random.choice(self.rooms).room_id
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

            # Metropolis 接受准则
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