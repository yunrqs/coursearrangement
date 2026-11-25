from sqlalchemy import Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TimeSlot(Base):
    """时间段：某星期的第几节（如 周一 1-2 节），区分可排与固定休息。"""

    __tablename__ = "timeslots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)  # 1=周一 ... 7=周日
    start_period: Mapped[int] = mapped_column(Integer, nullable=False)  # 起始节次
    end_period: Mapped[int] = mapped_column(Integer, nullable=False)  # 结束节次

    # FR-7.1：区分可排时间片与固定休息（非教学）时间片
    is_teaching: Mapped[bool] = mapped_column(Boolean, default=True)  # 是否为可排教学时间片
    is_fixed_rest: Mapped[bool] = mapped_column(Boolean, default=False)  # 是否为固定休息时间片

    @property
    def label(self) -> str:
        return f"周{self.day_of_week} {self.start_period}-{self.end_period}节"
