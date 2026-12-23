"""通用 CRUD 路由工厂：为教师/班级/教室/课程生成标准增删改查接口。

四个资源结构高度一致，抽成工厂避免四处重复代码。
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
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
    write_dependencies: list | None = None,
    delete_hook=None,
) -> APIRouter:
    """通用 CRUD 路由。

    dependencies 作用于全部接口（只读鉴权）；write_dependencies 只作用于新增/修改/删除，
    用于「登录即可查询、仅管理员可维护」的主数据资源。

    delete_hook(db, obj, cascade)：删除前调用。未传 cascade=true 时可抛 400 说明关联数量，
    传 true 时执行级联清理，供前端二次确认后重试。
    """
    router = APIRouter(prefix=prefix, tags=[tag], dependencies=dependencies or [])
    _write = write_dependencies or []

    @router.get("", response_model=list[read_schema])
    def list_items(db: Session = Depends(get_db)):
        return db.scalars(select(model)).all()

    @router.post("", response_model=read_schema, dependencies=_write)
    def create_item(payload: create_schema, db: Session = Depends(get_db)):
        obj = model(**payload.model_dump())
        db.add(obj)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=400, detail="保存失败：编号或名称与已有数据重复")
        db.refresh(obj)
        return obj

    @router.put("/{item_id}", response_model=read_schema, dependencies=_write)
    def update_item(item_id: int, payload: update_schema, db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if obj is None:
            raise HTTPException(status_code=404, detail="记录不存在")
        for key, value in payload.model_dump().items():
            setattr(obj, key, value)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=400, detail="保存失败：编号或名称与已有数据重复")
        db.refresh(obj)
        return obj

    @router.delete("/{item_id}", dependencies=_write)
    def delete_item(item_id: int, cascade: bool = False, db: Session = Depends(get_db)):
        obj = db.get(model, item_id)
        if obj is None:
            raise HTTPException(status_code=404, detail="记录不存在")
        if delete_hook is not None:
            delete_hook(db, obj, cascade)
        db.delete(obj)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail="该记录已被课程、用户或排课数据引用，请先解除关联再删除",
            )
        return {"message": "删除成功"}

    return router