"""时间段接口：查询与维护（FR-7.1/7.2）。"""
from fastapi import Depends

from app.api.crud import create_crud_router
from app.core.security import get_current_user, require_permission
from app.models import TimeSlot
from app.schemas import TimeSlotRead, TimeSlotCreate, TimeSlotUpdate

timeslot_router = create_crud_router(
    TimeSlot,
    TimeSlotRead,
    TimeSlotCreate,
    TimeSlotUpdate,
    "/timeslots",
    "时间段",
    dependencies=[Depends(get_current_user)],
    write_dependencies=[Depends(require_permission("config:manage"))],
)
