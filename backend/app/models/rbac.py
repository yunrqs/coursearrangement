from sqlalchemy import String, Integer, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SysRole(Base):
    """角色（FR-1.4）：内置管理员/教务/教师/学生，可自定义。"""

    __tablename__ = "sys_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    data_scope: Mapped[int] = mapped_column(Integer, default=1)  # 数据范围：1=全部 2=本校区 3=本人
    sort_no: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[int] = mapped_column(Integer, default=1)


class SysPermission(Base):
    """权限点（FR-1.5）：细粒度接口/按钮访问权限。"""

    __tablename__ = "sys_permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    type: Mapped[str] = mapped_column(String(20), default="api")  # api / button / data
    resource_path: Mapped[str | None] = mapped_column(String(200), nullable=True)  # 资源路径，如 /api/teachers
    http_method: Mapped[str | None] = mapped_column(String(10), nullable=True)  # GET/POST/PUT/DELETE
    status: Mapped[int] = mapped_column(Integer, default=1)


class SysMenu(Base):
    """菜单（FR-1.6）：树形结构，前端据此动态渲染路由。"""

    __tablename__ = "sys_menus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("sys_menus.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    type: Mapped[str] = mapped_column(String(20), default="menu")  # menu / button
    route_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    route_path: Mapped[str | None] = mapped_column(String(200), nullable=True)
    component_path: Mapped[str | None] = mapped_column(String(200), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(50), nullable=True)
    permission_code: Mapped[str | None] = mapped_column(String(50), nullable=True)  # 关联权限点编码
    is_hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_no: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[int] = mapped_column(Integer, default=1)


class SysUserRole(Base):
    """用户—角色关联（独立成表，便于直接查询权限链路）。"""

    __tablename__ = "sys_user_roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("sys_roles.id"), nullable=False)


class SysRoleMenu(Base):
    """角色—菜单关联。"""

    __tablename__ = "sys_role_menus"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("sys_roles.id"), nullable=False)
    menu_id: Mapped[int] = mapped_column(ForeignKey("sys_menus.id"), nullable=False)


class SysRolePermission(Base):
    """角色—权限关联。"""

    __tablename__ = "sys_role_permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("sys_roles.id"), nullable=False)
    permission_id: Mapped[int] = mapped_column(ForeignKey("sys_permissions.id"), nullable=False)
