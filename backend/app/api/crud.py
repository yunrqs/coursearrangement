"""通用 CRUD 路由工厂：为教师/班级/教室/课程生成标准增删改查接口。

四个资源结构高度一致，抽成工厂避免四处重复代码。
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db


def create_crud_router(
    model,
    read_schema,
    create_schema,
    update_schema,
    prefix: str,
    tag: str,
    dependencies: list | None = None,
) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[tag], dependencies=dependencies or [])

    @router.get("", response_model=list[read_schema])
    def list_items(db: Session = Depends(get_db)):
        return db.scalars(select(model)).all()

    @router.post("", response_model=read_schema)
    def create_item(payload: create_schema, db: Session = Depends(get_db)):
        obj = model(**payload.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    @router.put("/{item_id}", response_model=read_schema)
    def update_item(item_id: int, payload: update_schema, db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if obj is None:
            raise HTTPException(status_code=404, detail="记录不存在")
        for key, value in payload.model_dump().items():
            setattr(obj, key, value)
        db.commit()
        db.refresh(obj)
        return obj

    @router.delete("/{item_id}")
    def delete_item(item_id: int, db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if obj is None:
            raise HTTPException(status_code=404, detail="记录不存在")
        db.delete(obj)
        db.commit()
        return {"message": "删除成功"}

    return router