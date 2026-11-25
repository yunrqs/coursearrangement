"""组织架构相关 schema：校区 / 学院 / 学段 / 年级。"""
from pydantic import BaseModel, ConfigDict


class CampusBase(BaseModel):
    code: str
    name: str
    address: str | None = None
    sort_no: int = 0
    status: int = 1


class CampusCreate(CampusBase):
    pass


class CampusUpdate(CampusBase):
    pass


class CampusRead(CampusBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class CollegeBase(BaseModel):
    code: str
    name: str
    campus_id: int | None = None
    sort_no: int = 0
    status: int = 1


class CollegeCreate(CollegeBase):
    pass


class CollegeUpdate(CollegeBase):
    pass


class CollegeRead(CollegeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class StageBase(BaseModel):
    code: str
    name: str
    level: int | None = None
    status: int = 1


class StageCreate(StageBase):
    pass


class StageUpdate(StageBase):
    pass


class StageRead(StageBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class GradeBase(BaseModel):
    code: str
    name: str
    stage_id: int | None = None
    campus_id: int | None = None
    entry_year: int | None = None
    status: int = 1


class GradeCreate(GradeBase):
    pass


class GradeUpdate(GradeBase):
    pass


class GradeRead(GradeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
