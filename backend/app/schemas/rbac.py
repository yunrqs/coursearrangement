"""RBAC 相关 schema：角色 / 权限 / 菜单。"""
from pydantic import BaseModel, ConfigDict


class RoleBase(BaseModel):
    code: str
    name: str
    data_scope: int = 1
    sort_no: int = 0
    status: int = 1


class RoleCreate(RoleBase):
    pass


class RoleUpdate(RoleBase):
    pass


class RoleRead(RoleBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class PermissionBase(BaseModel):
    code: str
    name: str
    type: str = "api"
    resource_path: str | None = None
    http_method: str | None = None
    status: int = 1


class PermissionCreate(PermissionBase):
    pass


class PermissionUpdate(PermissionBase):
    pass


class PermissionRead(PermissionBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class MenuBase(BaseModel):
    code: str
    parent_id: int | None = None
    name: str
    type: str = "menu"
    route_name: str | None = None
    route_path: str | None = None
    component_path: str | None = None
    icon: str | None = None
    permission_code: str | None = None
    is_hidden: bool = False
    sort_no: int = 0
    status: int = 1


class MenuCreate(MenuBase):
    pass


class MenuUpdate(MenuBase):
    pass


class MenuRead(MenuBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
