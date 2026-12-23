"""教师 / 班级 / 教室 / 课程的请求与响应 schema。"""
from pydantic import BaseModel, ConfigDict


# ------------------------- 教师 -------------------------

class TeacherBase(BaseModel):
    name: str
    code: str
    title: str | None = None
    user_id: int | None = None
    forbidden_time_slots: str | None = None  # JSON 数组字符串
    college_id: int | None = None


class TeacherCreate(TeacherBase):
    pass


class TeacherUpdate(TeacherBase):
    pass


class TeacherRead(TeacherBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ------------------------- 班级 -------------------------

class ClassBase(BaseModel):
    name: str
    code: str
    forbidden_time_slots: str | None = None
    college_id: int | None = None
    grade_id: int | None = None


class ClassCreate(ClassBase):
    pass


class ClassUpdate(ClassBase):
    pass


class ClassRead(ClassBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_count: int = 0  # 实际学生数，由学生归属自动统计


class ClassStudentAssign(BaseModel):
    user_ids: list[int] = []


# ------------------------- 教室 -------------------------

class ClassroomBase(BaseModel):
    name: str
    code: str
    capacity: int = 0
    room_type: str = "普通"
    building: str | None = None
    floor_no: str | None = None
    college_id: int | None = None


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
    total_hours: int | None = None
    need_room_type: str | None = None
    term: str | None = None
    priority_level: int = 0
    need_continuous: bool = False
    continuous_size: int = 2
    need_fixed_time: bool = False
    fixed_weekday: int | None = None
    fixed_period: int | None = None
    need_fixed_room: bool = False
    fixed_room_id: int | None = None
    allow_conflict: bool = False


class CourseCreate(CourseBase):
    pass


class CourseUpdate(CourseBase):
    pass


class CourseRead(CourseBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    # 列表展示用的冗余名称（由接口联表填充，新建/修改返回时为空）
    teacher_name: str | None = None
    class_name: str | None = None
