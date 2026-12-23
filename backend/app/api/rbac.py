"""RBAC 接口：角色 / 权限 / 菜单 CRUD + 角色分配（FR-1.4/1.5/1.6）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.crud import create_crud_router
from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models import (
    SysRole,
    SysPermission,
    SysMenu,
    SysRolePermission,
    SysRoleMenu,
)
from app.schemas import (
    RoleRead, RoleCreate, RoleUpdate,
    PermissionRead, PermissionCreate, PermissionUpdate,
    MenuRead, MenuCreate, MenuUpdate,
    RolePermissionAssign, RoleMenuAssign,
)

_auth = [Depends(get_current_user)]
_rbac_write = [Depends(require_permission("system:rbac:manage"))]

role_router = create_crud_router(SysRole, RoleRead, RoleCreate, RoleUpdate, "/roles", "角色", dependencies=_auth, write_dependencies=_rbac_write)
permission_router = create_crud_router(SysPermission, PermissionRead, PermissionCreate, PermissionUpdate, "/permissions", "权限", dependencies=_auth, write_dependencies=_rbac_write)
menu_router = create_crud_router(SysMenu, MenuRead, MenuCreate, MenuUpdate, "/menus", "菜单", dependencies=_auth, write_dependencies=_rbac_write)


# ---------------- 角色—权限 ----------------

@role_router.get("/{role_id}/permissions")
def get_role_permissions(role_id: int, db: Session = Depends(get_db)):
    ids = db.scalars(
        select(SysRolePermission.permission_id).where(SysRolePermission.role_id == role_id)
    ).all()
    return {"permission_ids": list(ids)}


@role_router.put("/{role_id}/permissions")
def assign_permissions(
    role_id: int,
    payload: RolePermissionAssign,
    db: Session = Depends(get_db),
    _: None = Depends(require_permission("system:rbac:manage")),
):
    if db.get(SysRole, role_id) is None:
        raise HTTPException(status_code=404, detail="角色不存在")

    for rel in db.scalars(select(SysRolePermission).where(SysRolePermission.role_id == role_id)).all():
        db.delete(rel)
    for pid in payload.permission_ids:
        db.add(SysRolePermission(role_id=role_id, permission_id=pid))

    db.commit()
    return {"message": "权限已更新", "permission_ids": payload.permission_ids}


# ---------------- 角色—菜单 ----------------

@role_router.get("/{role_id}/menus")
def get_role_menus(role_id: int, db: Session = Depends(get_db)):
    ids = db.scalars(
        select(SysRoleMenu.menu_id).where(SysRoleMenu.role_id == role_id)
    ).all()
    return {"menu_ids": list(ids)}


@role_router.put("/{role_id}/menus")
def assign_menus(
    role_id: int,
    payload: RoleMenuAssign,
    db: Session = Depends(get_db),
    _: None = Depends(require_permission("system:rbac:manage")),
):
    if db.get(SysRole, role_id) is None:
        raise HTTPException(status_code=404, detail="角色不存在")

    for rel in db.scalars(select(SysRoleMenu).where(SysRoleMenu.role_id == role_id)).all():
        db.delete(rel)
    for mid in payload.menu_ids:
        db.add(SysRoleMenu(role_id=role_id, menu_id=mid))

    db.commit()
    return {"message": "菜单已更新", "menu_ids": payload.menu_ids}
