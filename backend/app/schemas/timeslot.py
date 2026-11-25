"""时间段相关 schema。"""
from pydantic import BaseModel, ConfigDict


class TimeSlotBase(BaseModel):
    day_of_week: int  # 1=周一 ... 7=周日
    start_period: int
    end_period: int
    is_teaching: bool = True
    is_fixed_rest: bool = False


class TimeSlotCreate(TimeSlotBase):
    pass


class TimeSlotUpdate(TimeSlotBase):
    pass


class TimeSlotRead(TimeSlotBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    label: str
