"""FastAPI 应用入口。"""
from fastapi import FastAPI

from app.core.config import settings
from app.api.resources import teacher_router, class_router, classroom_router, course_router
from app.api.schedule import router as schedule_router

app = FastAPI(title=settings.app_name)

# 统一加 /api 前缀（前端 vite 代理把 /api 转发到后端）
app.include_router(teacher_router, prefix="/api")
app.include_router(class_router, prefix="/api")
app.include_router(classroom_router, prefix="/api")
app.include_router(course_router, prefix="/api")
app.include_router(schedule_router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.app_name}