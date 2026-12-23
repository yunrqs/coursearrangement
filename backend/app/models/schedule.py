from datetime import datetime

from sqlalchemy import String, Integer, ForeignKey, DateTime, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Schedule(Base):
    """排课方案：一次自动排课的结果，支持版本管理。"""

    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)  # 版本号
    is_default: Mapped[bool] = mapped_column(default=False)  # 是否为当前生效方案
    owner_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )  # 个人课表所属用户（学生导入的个人课表），普通方案为空
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ScheduleItem(Base):
    """排课条目：一次排课方案中的一个具体排课单元格。"""

    __tablename__ = "schedule_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    schedule_id: Mapped[int] = mapped_column(ForeignKey("schedules.id"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    timeslot_id: Mapped[int] = mapped_column(ForeignKey("timeslots.id"), nullable=False)
    classroom_id: Mapped[int] = mapped_column(ForeignKey("classrooms.id"), nullable=False)
    # 上课周次，规范化文本如 "1-13,15-17"、"7-9单"；为空表示每周都上
    weeks: Mapped[str | None] = mapped_column(Text, nullable=True)


class ScheduleRunLog(Base):
    """排课执行记录：一次排课的批次、参数、耗时与结果摘要（FR-8.5）。"""

    __tablename__ = "schedule_run_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch: Mapped[str] = mapped_column(String(40), nullable=False)  # 批次号
    schedule_id: Mapped[int | None] = mapped_column(
        ForeignKey("schedules.id"), nullable=True
    )  # 关联排课方案（可空）
    params: Mapped[str] = mapped_column(Text, nullable=False, default="{}")  # 算法参数 JSON
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="{}")  # 结果摘要 JSON
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 耗时（毫秒）
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ScheduleAdjustLog(Base):
    """调课日志：人工调整某排课条目的前后变化与操作人（FR-8 人工调整）。"""

    __tablename__ = "schedule_adjust_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    schedule_item_id: Mapped[int] = mapped_column(ForeignKey("schedule_items.id"), nullable=False)
    schedule_id: Mapped[int] = mapped_column(ForeignKey("schedules.id"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)

    before_timeslot_id: Mapped[int | None] = mapped_column(ForeignKey("timeslots.id"), nullable=True)
    before_classroom_id: Mapped[int | None] = mapped_column(ForeignKey("classrooms.id"), nullable=True)
    after_timeslot_id: Mapped[int | None] = mapped_column(ForeignKey("timeslots.id"), nullable=True)
    after_classroom_id: Mapped[int | None] = mapped_column(ForeignKey("classrooms.id"), nullable=True)

    operator_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    operator_name: Mapped[str | None] = mapped_column(String(50), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())