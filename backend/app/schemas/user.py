"""用户与认证相关 schema。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserBase(BaseModel):
    username: str
    real_name: str
    role: str = "teacher"  # admin / teacher / student
    status: int = 1
    class_id: int | None = None  # 学生所属行政班


class UserCreate(UserBase):
    password: str


class UserUpdate(UserBase):
    password: str | None = None  # 提供则重置密码


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    real_name: str
    role: str
    status: int
    class_id: int | None = None
    last_login_at: datetime | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class UserRoleAssign(BaseModel):
    role_ids: list[int]


class RolePermissionAssign(BaseModel):
    permission_ids: list[int]


class RoleMenuAssign(BaseModel):
    menu_ids: list[int]
