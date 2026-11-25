"""组织架构接口：校区 / 学院 / 学段 / 年级（FR-2）。"""
from fastapi import Depends

from app.api.crud import create_crud_router
from app.core.security import get_current_user
from app.models import Campus, College, Stage, Grade
from app.schemas import (
    CampusRead, CampusCreate, CampusUpdate,
    CollegeRead, CollegeCreate, CollegeUpdate,
    StageRead, StageCreate, StageUpdate,
    GradeRead, GradeCreate, GradeUpdate,
)

_auth = [Depends(get_current_user)]

campus_router = create_crud_router(Campus, CampusRead, CampusCreate, CampusUpdate, "/campuses", "校区", dependencies=_auth)
college_router = create_crud_router(College, CollegeRead, CollegeCreate, CollegeUpdate, "/colleges", "学院", dependencies=_auth)
stage_router = create_crud_router(Stage, StageRead, StageCreate, StageUpdate, "/stages", "学段", dependencies=_auth)
grade_router = create_crud_router(Grade, GradeRead, GradeCreate, GradeUpdate, "/grades", "年级", dependencies=_auth)
