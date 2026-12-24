"""排课方案相关 schema。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ScheduleGenerateRequest(BaseModel):
    """触发自动排课的请求。

    可携带算法参数与学期过滤；缺省时算法参数走 settings 默认值。
    """

    name: str = "自动排课方案"
    term: str | None = None  # 按学期隔离（FR-3.3），缺省排全部学期
    initial_temp: float | None = None
    cooling_rate: float | None = None
    max_iterations: int | None = None


class ScheduleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    version: int
    is_default: bool
    created_at: datetime


class ScheduleItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    schedule_id: int
    course_id: int
    timeslot_id: int
    classroom_id: int
    weeks: str | None = None


class ScheduleItemDetailRead(BaseModel):
    """排课条目详情：附带课程/教师/班级/时间段/教室名称，供前端课表网格直接展示。"""

    id: int
    schedule_id: int
    course_id: int
    course_name: str
    course_code: str
    teacher_id: int
    teacher_name: str
    class_id: int
    class_name: str
    timeslot_id: int
    day_of_week: int
    start_period: int
    end_period: int
    classroom_id: int
    classroom_name: str
    room_type: str | None = None
    weeks: str | None = None
    # 该条目是否与同学期其他条目冲突（教师/班级/教室时间重叠）
    conflict: bool = False
    conflict_types: list[str] = []


class UnscheduledReason(BaseModel):
    course_id: int
    reason: str


class TaskDetail(BaseModel):
    """单个排课任务的结果明细。"""

    course_id: int
    status: str
    course_name: str | None = None
    teacher_name: str | None = None
    class_name: str | None = None
    weekly_hours: int | None = None
    term: str | None = None


class ScheduleSummary(BaseModel):
    """排课结果摘要（FR-8.4）。"""

    total_tasks: int
    scheduled: int
    conflicts: int
    unscheduled: int
    success_rate: float
    unscheduled_reasons: list[UnscheduledReason]
    best_cost: float
    tasks: list[TaskDetail] = []


class ScheduleGenerateResponse(BaseModel):
    schedule: ScheduleRead
    summary: ScheduleSummary


class ScheduleRunLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    batch: str
    schedule_id: int | None
    params: str
    summary: str
    duration_ms: int
    created_at: datetime


class EnrollmentSaveRequest(BaseModel):
    """学生提交自己的选课（整份覆盖）。"""

    course_ids: list[int] = []


class ScheduleItemAdjustRequest(BaseModel):
    """调课：修改某条目的时间段或教室。"""

    timeslot_id: int | None = None
    classroom_id: int | None = None
    force: bool = False  # 强制保存：跳过冲突校验


class ConflictCheckRequest(BaseModel):
    """冲突检测：假设把某课程排到某 (时间段, 教室)，检测是否冲突。"""

    schedule_id: int
    course_id: int
    timeslot_id: int
    classroom_id: int
    item_id: int | None = None  # 正在检测的排课条目 id（排除自身，并用其周次判断）


class ConflictItem(BaseModel):
    type: str  # 冲突类型编码，如 TEACHER_CONFLICT
    message: str  # 冲突描述
    course_id: int | None = None  # 与之冲突的课程 id
    course_name: str | None = None  # 与之冲突的课程名
    teacher_name: str | None = None  # 冲突课程教师
    classroom_name: str | None = None  # 冲突课程教室
    time_label: str | None = None  # 冲突课程时段，如「周一 第3-5节」


class ConflictCheckResponse(BaseModel):
    has_conflict: bool
    conflicts: list[ConflictItem]


class ConflictParty(BaseModel):
    """冲突对中的一方课程信息。"""

    course_id: int
    course_name: str
    course_code: str
    teacher_name: str | None = None
    classroom_name: str | None = None
    time_label: str


class ConflictPair(BaseModel):
    """一对冲突的两门课程。"""

    a: ConflictParty
    b: ConflictParty
    types: list[str]  # 冲突类型：教师/教室


class ScheduleAdjustLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    schedule_item_id: int
    schedule_id: int
    course_id: int
    before_timeslot_id: int | None
    before_classroom_id: int | None
    after_timeslot_id: int | None
    after_classroom_id: int | None
    before_time_label: str | None = None  # 调整前时间段（如 周一 第1-2节）
    before_classroom_name: str | None = None  # 调整前教室名
    after_time_label: str | None = None
    after_classroom_name: str | None = None
    operator_id: int | None
    operator_name: str | None
    created_at: datetime
