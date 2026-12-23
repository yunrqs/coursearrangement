"""用户管理接口：增删改查 + 角色同步（FR-1.2/1.7）。

仅管理员可访问；新增/修改用户时同步 sys_user_roles，保证菜单与功能点即时生效。
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.class_roster import sync_class_count
from app.core.database import get_db
from app.core.security import get_current_user, hash_password, require_roles
from app.models import User, Teacher, Class, SysRole, SysUserRole
from app.schemas import UserRead, UserCreate, UserUpdate, UserRoleAssign

router = APIRouter(
    prefix="/users",
    tags=["用户"],
    dependencies=[Depends(get_current_user), Depends(require_roles("admin"))],
)

VALID_ROLES = ("admin", "teacher", "student")


class UserStatusUpdate(BaseModel):
    status: int


class UserPasswordUpdate(BaseModel):
    password: str


def _guard_admin(user: User, status: int | None = None, role: str | None = None) -> None:
    """管理员账号不允许被禁用或改成其他角色，避免系统失去管理员无法登录。"""
    if user.role != "admin":
        return
    if status is not None and not status:
        raise HTTPException(status_code=400, detail="管理员账号不可禁用")
    if role is not None and role != "admin":
        raise HTTPException(status_code=400, detail="管理员账号不可改为其他角色")


def _normalize_class_id(db: Session, data: dict) -> None:
    """非学生不允许挂班级；学生必须选择存在的行政班，否则无法导入个人课表。"""
    if data.get("role") != "student":
        data["class_id"] = None
        return
    class_id = data.get("class_id")
    if class_id is None:
        raise HTTPException(status_code=400, detail="学生账号必须选择所属行政班")
    if db.get(Class, class_id) is None:
        raise HTTPException(status_code=400, detail="所选行政班不存在，请刷新后重新选择")


def _sync_role_by_code(db: Session, user: User) -> None:
    """按用户上的 role 编码重建角色关联（角色编码不存在则跳过）。"""
    role = db.scalar(select(SysRole).where(SysRole.code == user.role))
    if role is None:
        return
    db.execute(delete(SysUserRole).where(SysUserRole.user_id == user.id))
    db.add(SysUserRole(user_id=user.id, role_id=role.id))


@router.get("", response_model=list[UserRead])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.id)).all()


@router.post("", response_model=UserRead)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    if payload.role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail="角色仅支持 admin/teacher/student")
    if db.scalar(select(User).where(User.username == payload.username)):
        raise HTTPException(status_code=400, detail="用户名已存在")
    data = payload.model_dump()
    password = data.pop("password")
    _normalize_class_id(db, data)
    user = User(**data, password_hash=hash_password(password))
    db.add(user)
    db.flush()
    _sync_role_by_code(db, user)
    sync_class_count(db, user.class_id)
    db.commit()
    db.refresh(user)
    return user


@router.put("/{user_id}", response_model=UserRead)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    data = payload.model_dump()
    password = data.pop("password", None)
    if data["role"] not in VALID_ROLES:
        raise HTTPException(status_code=400, detail="角色仅支持 admin/teacher/student")
    if db.scalar(select(User).where(User.username == data["username"], User.id != user_id)):
        raise HTTPException(status_code=400, detail="用户名已存在")

    _guard_admin(user, data.get("status"), data.get("role"))
    _normalize_class_id(db, data)

    old_class_id = user.class_id
    role_changed = data["role"] != user.role
    for key, value in data.items():
        setattr(user, key, value)
    if password:
        user.password_hash = hash_password(password)
    if role_changed:
        _sync_role_by_code(db, user)

    db.flush()
    sync_class_count(db, old_class_id)
    sync_class_count(db, user.class_id)
    db.commit()
    db.refresh(user)
    return user


@router.put("/{user_id}/status", response_model=UserRead)
def update_user_status(user_id: int, payload: UserStatusUpdate, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    _guard_admin(user, status=payload.status)
    user.status = 1 if payload.status else 0
    db.commit()
    db.refresh(user)
    return user


@router.put("/{user_id}/password")
def reset_user_password(user_id: int, payload: UserPasswordUpdate, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="密码至少 6 位")
    user.password_hash = hash_password(payload.password)
    db.commit()
    return {"message": "密码已重置"}


@router.delete("/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    old_class_id = user.class_id
    # 解除教师档案对账号的引用，避免外键约束阻断删除
    for teacher in db.scalars(select(Teacher).where(Teacher.user_id == user_id)).all():
        teacher.user_id = None
    db.execute(delete(SysUserRole).where(SysUserRole.user_id == user_id))

    db.delete(user)
    db.flush()
    sync_class_count(db, old_class_id)
    db.commit()
    return {"message": "删除成功"}


@router.put("/{user_id}/roles")
def assign_roles(user_id: int, payload: UserRoleAssign, db: Session = Depends(get_db)):
    if db.get(User, user_id) is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    db.execute(delete(SysUserRole).where(SysUserRole.user_id == user_id))
    for role_id in payload.role_ids:
        db.add(SysUserRole(user_id=user_id, role_id=role_id))

    db.commit()
    return {"message": "角色已更新", "role_ids": payload.role_ids}
