"""排课方案相关 schema。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ScheduleGenerateRequest(BaseModel):
    """触发自动排课的请求（目前无额外参数，算法参数走默认配置）。"""
    name: str = "自动排课方案"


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