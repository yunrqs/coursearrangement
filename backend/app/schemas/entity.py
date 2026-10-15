"""教师 / 班级 / 教室 / 课程的请求与响应 schema。"""
from pydantic import BaseModel, ConfigDict


# ------------------------- 教师 -------------------------

class TeacherBase(BaseModel):
    name: str
    code: str
    title: str | None = None


class TeacherCreate(TeacherBase):
    pass


class TeacherUpdate(TeacherBase):
    pass


class TeacherRead(TeacherBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int | None = None


# ------------------------- 班级 -------------------------

class ClassBase(BaseModel):
    name: str
    code: str
    student_count: int = 0


class ClassCreate(ClassBase):
    pass


class ClassUpdate(ClassBase):
    pass


class ClassRead(ClassBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ------------------------- 教室 -------------------------

class ClassroomBase(BaseModel):
    name: str
    code: str
    capacity: int = 0
    room_type: str = "普通"


class ClassroomCreate(ClassroomBase):
    pass


class ClassroomUpdate(ClassroomBase):
    pass


class ClassroomRead(ClassroomBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ------------------------- 课程 -------------------------

class CourseBase(BaseModel):
    name: str
    code: str
    teacher_id: int
    class_id: int
    weekly_hours: int = 2
    need_room_type: str | None = None


class CourseCreate(CourseBase):
    pass


class CourseUpdate(CourseBase):
    pass


class CourseRead(CourseBase):
    model_config = ConfigDict(from_attributes=True)
    id: int