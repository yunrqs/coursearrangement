"""FastAPI 应用入口。"""
from fastapi import FastAPI

from app.core.config import settings
from app.api.resources import teacher_router, class_router, classroom_router
from app.api.class_roster import router as class_roster_router
from app.api.schedule import router as schedule_router
from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.rbac import role_router, permission_router, menu_router
from app.api.organization import campus_router, college_router, stage_router, grade_router
from app.api.timeslots import timeslot_router
from app.api.config import router as config_router
from app.api.courses import router as courses_router
from app.api.stats import stats_router, free_router
from app.api.me import router as me_router

app = FastAPI(title=settings.app_name)

# 统一加 /api 前缀（前端 vite 代理把 /api 转发到后端）
_routers = [
    auth_router,
    users_router,
    role_router,
    permission_router,
    menu_router,
    campus_router,
    college_router,
    stage_router,
    grade_router,
    teacher_router,
    class_router,
    class_roster_router,
    classroom_router,
    timeslot_router,
    config_router,
    courses_router,
    schedule_router,
    stats_router,
    free_router,
    me_router,
]
for r in _routers:
    app.include_router(r, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}
