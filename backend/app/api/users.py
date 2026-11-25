"""用户管理接口：增删改查 + 角色分配（FR-1.2/1.7）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, hash_password
from app.models import User, Teacher, SysUserRole
from app.schemas import UserRead, UserCreate, UserUpdate, UserRoleAssign

router = APIRouter(prefix="/users", tags=["用户"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[UserRead])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(User)).all()


@router.post("", response_model=UserRead)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.username == payload.username)):
        raise HTTPException(status_code=400, detail="用户名已存在")
    data = payload.model_dump()
    password = data.pop("password")
    user = User(**data, password_hash=hash_password(password))
    db.add(user)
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

    exists = db.scalar(select(User).where(User.username == data["username"], User.id != user_id))
    if exists:
        raise HTTPException(status_code=400, detail="用户名已存在")

    for key, value in data.items():
        setattr(user, key, value)
    if password:
        user.password_hash = hash_password(password)

    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    # 解除教师档案对账号的引用，避免外键约束阻断删除
    for teacher in db.scalars(select(Teacher).where(Teacher.user_id == user_id)).all():
        teacher.user_id = None
    for rel in db.scalars(select(SysUserRole).where(SysUserRole.user_id == user_id)).all():
        db.delete(rel)

    db.delete(user)
    db.commit()
    return {"message": "删除成功"}


@router.put("/{user_id}/roles")
def assign_roles(user_id: int, payload: UserRoleAssign, db: Session = Depends(get_db)):
    if db.get(User, user_id) is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    for rel in db.scalars(select(SysUserRole).where(SysUserRole.user_id == user_id)).all():
        db.delete(rel)
    for role_id in payload.role_ids:
        db.add(SysUserRole(user_id=user_id, role_id=role_id))

    db.commit()
    return {"message": "角色已更新", "role_ids": payload.role_ids}
