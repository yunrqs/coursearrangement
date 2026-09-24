from sqlalchemy import String, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Teacher(Base):
    """教师：授课主体，可关联一个登录账号。"""

    __tablename__ = "teachers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # 工号
    title: Mapped[str | None] = mapped_column(String(20))  # 职称
    # 教师时间偏好后续可扩展为独立表，这里先留字段说明
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class Class(Base):
    """班级：排课的基本单位之一。"""

    __tablename__ = "classes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # 班级编号
    student_count: Mapped[int] = mapped_column(Integer, default=0)


class Classroom(Base):
    """教室：有容量和类型，参与约束校验。"""

    __tablename__ = "classrooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=0)
    room_type: Mapped[str] = mapped_column(String(20), default="普通")  # 普通 / 机房 / 实验室 / 体育馆