from datetime import datetime

from sqlalchemy import String, Integer, Text, ForeignKey, Boolean, DateTime, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Course(Base):
    """课程：一个待排课的教学任务（课程 + 教师 + 班级 + 周学时 + 约束）。

    复用为「排课任务」：算法约束（固定时间、连堂、禁排、优先级等）直接承载在本表。
    """

    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # 课程编号
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id"), nullable=False)
    co_teachers: Mapped[str | None] = mapped_column(String(100), nullable=True)  # 同堂多教师（顿号分隔，含教师名）
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"), nullable=False)
    weekly_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=2)  # 每周学时（需安排的节数）
    total_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 总学时（学期总量，排课时按周数折算）
    # 周次计划（JSON）：来自课表导入的每次课节次跨度与上课周次，如 [{"span":2,"weeks":"1-13,15-17"}]
    weeks_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    need_room_type: Mapped[str | None] = mapped_column(String(20))  # 需要的教室类型，空则不限制

    # 学期隔离（FR-3.3），如 "2025-2026-1"
    term: Mapped[str | None] = mapped_column(String(20), nullable=True)
    # 优先级（FR-3.6），数值越大越优先，默认 0
    priority_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # 连堂约束（H7）：need_continuous 是否连排，continuous_size 连排节数
    need_continuous: Mapped[bool] = mapped_column(Boolean, default=False)
    continuous_size: Mapped[int] = mapped_column(Integer, default=2)

    # 固定时间约束（H6）
    need_fixed_time: Mapped[bool] = mapped_column(Boolean, default=False)
    fixed_weekday: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1=周一 ... 7=周日
    fixed_period: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 固定起始节次

    # 固定教室约束
    need_fixed_room: Mapped[bool] = mapped_column(Boolean, default=False)
    fixed_room_id: Mapped[int | None] = mapped_column(ForeignKey("classrooms.id"), nullable=True)

    # 是否允许冲突（特殊课程可放开硬约束，默认不允许）
    allow_conflict: Mapped[bool] = mapped_column(Boolean, default=False)


class StudentEnrollment(Base):
    """学生选课关系：学生实际修读的课程（行政班课表是全班并集，需按个人选课过滤）。"""

    __tablename__ = "student_enrollments"
    __table_args__ = (UniqueConstraint("student_id", "course_id", name="uk_student_course"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
