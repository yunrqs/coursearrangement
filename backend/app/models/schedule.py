from datetime import datetime

from sqlalchemy import String, Integer, ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Schedule(Base):
    """排课方案：一次自动排课的结果，支持版本管理。"""

    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)  # 版本号
    is_default: Mapped[bool] = mapped_column(default=False)  # 是否为当前生效方案
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ScheduleItem(Base):
    """排课条目：一次排课方案中的一个具体排课单元格。"""

    __tablename__ = "schedule_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    schedule_id: Mapped[int] = mapped_column(ForeignKey("schedules.id"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    timeslot_id: Mapped[int] = mapped_column(ForeignKey("timeslots.id"), nullable=False)
    classroom_id: Mapped[int] = mapped_column(ForeignKey("classrooms.id"), nullable=False)