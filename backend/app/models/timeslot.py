from sqlalchemy import Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TimeSlot(Base):
    """时间段：某星期的第几节（如 周一 1-2 节）。"""

    __tablename__ = "timeslots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)  # 1=周一 ... 7=周日
    start_period: Mapped[int] = mapped_column(Integer, nullable=False)  # 起始节次
    end_period: Mapped[int] = mapped_column(Integer, nullable=False)  # 结束节次

    @property
    def label(self) -> str:
        return f"周{self.day_of_week} {self.start_period}-{self.end_period}节"