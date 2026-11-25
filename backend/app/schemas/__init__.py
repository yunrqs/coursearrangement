"""Pydantic 数据模型（请求/响应），供接口层使用。"""
from app.schemas.entity import (
    TeacherCreate,
    TeacherRead,
    TeacherUpdate,
    ClassCreate,
    ClassRead,
    ClassUpdate,
    ClassroomCreate,
    ClassroomRead,
    ClassroomUpdate,
    CourseCreate,
    CourseRead,
    CourseUpdate,
)
from app.schemas.schedule import ScheduleGenerateRequest, ScheduleItemRead, ScheduleRead
from app.schemas.timeslot import TimeSlotCreate, TimeSlotRead, TimeSlotUpdate
from app.schemas.organization import (
    CampusCreate,
    CampusRead,
    CampusUpdate,
    CollegeCreate,
    CollegeRead,
    CollegeUpdate,
    StageCreate,
    StageRead,
    StageUpdate,
    GradeCreate,
    GradeRead,
    GradeUpdate,
)
from app.schemas.rbac import (
    RoleCreate,
    RoleRead,
    RoleUpdate,
    PermissionCreate,
    PermissionRead,
    PermissionUpdate,
    MenuCreate,
    MenuRead,
    MenuUpdate,
)
from app.schemas.user import (
    UserCreate,
    UserRead,
    UserUpdate,
    LoginRequest,
    TokenResponse,
    UserRoleAssign,
    RolePermissionAssign,
    RoleMenuAssign,
)

__all__ = [
    "TeacherCreate", "TeacherRead", "TeacherUpdate",
    "ClassCreate", "ClassRead", "ClassUpdate",
    "ClassroomCreate", "ClassroomRead", "ClassroomUpdate",
    "CourseCreate", "CourseRead", "CourseUpdate",
    "ScheduleGenerateRequest", "ScheduleItemRead", "ScheduleRead",
    "TimeSlotCreate", "TimeSlotRead", "TimeSlotUpdate",
    "CampusCreate", "CampusRead", "CampusUpdate",
    "CollegeCreate", "CollegeRead", "CollegeUpdate",
    "StageCreate", "StageRead", "StageUpdate",
    "GradeCreate", "GradeRead", "GradeUpdate",
    "RoleCreate", "RoleRead", "RoleUpdate",
    "PermissionCreate", "PermissionRead", "PermissionUpdate",
    "MenuCreate", "MenuRead", "MenuUpdate",
    "UserCreate", "UserRead", "UserUpdate",
    "LoginRequest", "TokenResponse", "UserRoleAssign",
    "RolePermissionAssign", "RoleMenuAssign",
]
