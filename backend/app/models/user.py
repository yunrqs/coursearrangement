from datetime import datetime

from sqlalchemy import String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    """系统用户：角色区分管理员/教务/教师/学生，通过 RBAC 关联表挂角色。"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="teacher")  # admin / teacher / student
    real_name: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[int] = mapped_column(Integer, nullable=False, default=1)  # 1=启用 0=禁用
    class_id: Mapped[int | None] = mapped_column(ForeignKey("classes.id"), nullable=True)  # 学生所属班级
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
