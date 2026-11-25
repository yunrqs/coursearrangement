from sqlalchemy import String, Integer, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Teacher(Base):
    """教师：授课主体，可关联一个登录账号，维护禁排时间与课时上限。"""

    __tablename__ = "teachers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # 工号
    title: Mapped[str | None] = mapped_column(String(20))  # 职称
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    # 课时上限（FR-4.4），None 表示不限制
    max_day_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_week_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # 禁排时间（FR-4.3），JSON 数组存储时间段 id，如 "[1,3,5]"
    forbidden_time_slots: Mapped[str | None] = mapped_column(Text, nullable=True)

    # 组织归属（可选，用于就近分配软约束）
    campus_id: Mapped[int | None] = mapped_column(ForeignKey("campuses.id"), nullable=True)
    college_id: Mapped[int | None] = mapped_column(ForeignKey("colleges.id"), nullable=True)


class Class(Base):
    """班级（行政班）：排课的基本单位之一，归属校区/学院/学段/年级。"""

    __tablename__ = "classes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)  # 班级编号
    student_count: Mapped[int] = mapped_column(Integer, default=0)

    # 禁排时间（FR-6.3），JSON 数组存储时间段 id
    forbidden_time_slots: Mapped[str | None] = mapped_column(Text, nullable=True)

    # 组织归属（FR-2.4）
    campus_id: Mapped[int | None] = mapped_column(ForeignKey("campuses.id"), nullable=True)
    college_id: Mapped[int | None] = mapped_column(ForeignKey("colleges.id"), nullable=True)
    stage_id: Mapped[int | None] = mapped_column(ForeignKey("stages.id"), nullable=True)
    grade_id: Mapped[int | None] = mapped_column(ForeignKey("grades.id"), nullable=True)


class Classroom(Base):
    """教室：有容量和类型，参与约束校验，归属校区/学院/教学楼。"""

    __tablename__ = "classrooms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, default=0)
    room_type: Mapped[str] = mapped_column(String(20), default="普通")  # 普通 / 机房 / 实验室 / 体育馆

    # 组织归属（FR-5.3）
    building: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 教学楼名称
    floor_no: Mapped[str | None] = mapped_column(String(10), nullable=True)  # 楼层
    campus_id: Mapped[int | None] = mapped_column(ForeignKey("campuses.id"), nullable=True)
    college_id: Mapped[int | None] = mapped_column(ForeignKey("colleges.id"), nullable=True)
