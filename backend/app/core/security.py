"""安全相关：密码哈希、JWT 令牌、鉴权与权限依赖。"""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models import (
    User,
    SysRole,
    SysPermission,
    SysMenu,
    SysUserRole,
    SysRolePermission,
    SysRoleMenu,
)

ALGORITHM = "HS256"
PASSWORD_SCHEME = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 100_000


# ---------------- 密码哈希 ----------------

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PASSWORD_ITERATIONS)
    return f"{PASSWORD_SCHEME}${PASSWORD_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    try:
        scheme, iterations, salt, hash_val = hashed.split("$")
        if scheme != PASSWORD_SCHEME:
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations))
        return secrets.compare_digest(dk.hex(), hash_val)
    except (ValueError, TypeError):
        return False


# ---------------- JWT 令牌 ----------------

def create_access_token(user_id: int, username: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])


# ---------------- 鉴权依赖 ----------------

def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未登录或凭证缺失")
    try:
        payload = decode_access_token(authorization[7:])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="凭证无效或已过期")
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise HTTPException(status_code=401, detail="用户不存在")
    if user.status != 1:
        raise HTTPException(status_code=403, detail="账号已禁用")
    return user


def require_roles(*roles: str):
    """按内置角色标识鉴权（admin/teacher/student）。"""

    def checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(status_code=403, detail="权限不足")
        return current_user

    return checker


def require_permission(perm_code: str):
    """按 RBAC 功能点鉴权（管理员默认拥有全部功能点）。"""

    def checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if not has_permission(db, current_user, perm_code):
            raise HTTPException(status_code=403, detail=f"权限不足：{perm_code}")
        return current_user

    return checker


# ---------------- 权限/菜单查询 ----------------

def has_permission(db: Session, user: User, perm_code: str) -> bool:
    """判断用户是否拥有某功能点；管理员直接放行，避免角色数据未同步时被误拦。"""
    if user.role == "admin":
        return True
    codes = db.scalars(
        select(SysPermission.code)
        .join(SysRolePermission, SysRolePermission.permission_id == SysPermission.id)
        .join(SysUserRole, SysUserRole.role_id == SysRolePermission.role_id)
        .where(SysUserRole.user_id == user.id)
    ).all()
    return perm_code in codes


def get_user_permissions(db: Session, user_id: int) -> list[str]:
    return list(
        db.scalars(
            select(SysPermission.code)
            .join(SysRolePermission, SysRolePermission.permission_id == SysPermission.id)
            .join(SysUserRole, SysUserRole.role_id == SysRolePermission.role_id)
            .where(SysUserRole.user_id == user_id)
        ).all()
    )


def get_user_menus(db: Session, user_id: int) -> list[dict]:
    """返回当前用户的菜单树，字段对齐前端动态路由/侧边栏约定。

    前端约定：type 1=目录 2=叶子菜单 3=按钮；path/component 驱动路由。
    后端 SysMenu.type 存 menu/button，这里按「是否有子节点」把目录标记为 1。
    """
    menus = db.execute(
        select(SysMenu)
        .join(SysRoleMenu, SysRoleMenu.menu_id == SysMenu.id)
        .join(SysUserRole, SysUserRole.role_id == SysRoleMenu.role_id)
        .where(SysUserRole.user_id == user_id, SysMenu.status == 1)
        .order_by(SysMenu.sort_no)
    ).scalars().all()

    nodes: dict[int, dict] = {}
    for m in menus:
        nodes[m.id] = {
            "id": m.id,
            "parentId": m.parent_id or 0,
            "name": m.name,
            "path": m.route_path or "",
            "component": m.component_path,
            "icon": m.icon,
            "type": 3 if m.type == "button" else 2,
            "sort": m.sort_no,
            "permission": m.permission_code or "",
            "visible": not m.is_hidden,
            "children": [],
        }

    roots: list[dict] = []
    for m in menus:
        node = nodes[m.id]
        parent = nodes.get(m.parent_id)
        if parent is not None:
            parent["children"].append(node)
            parent["type"] = 1  # 有子节点 → 目录
        else:
            roots.append(node)
    return roots
