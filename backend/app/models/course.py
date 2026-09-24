from sqlalchemy import String, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Course(Base):
    """课程：一个待排课的教学任务（课程 + 教师 + 班级 + 周学时）。"""

    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # 课程编号
    teacher_id: Mapped[int] = mapped_column(ForeignKey("teachers.id"), nullable=False)
    class_id: Mapped[int] = mapped_column(ForeignKey("classes.id"), nullable=False)
    weekly_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=2)  # 每周学时（需安排的节数）
    need_room_type: Mapped[str | None] = mapped_column(String(20))  # 需要的教室类型，空则不限制