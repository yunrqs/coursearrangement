"""系统配置接口：排课规则与功能开关（FR-7.3/7.4）。"""
import json

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models import SystemConfig

router = APIRouter(prefix="/config", tags=["系统配置"], dependencies=[Depends(get_current_user)])

DEFAULT_RULES = {
    "allow_weekend": False,
    "max_continuous_size": 2,
    "default_max_day_hours": 6,
    "default_max_week_hours": 20,
    "semester_weeks": 17,
}

DEFAULT_SWITCHES = {
    "enable_priority": True,
    "enable_continuous": True,
    "enable_fixed_time": True,
    "enable_teacher_preference": True,
}


def _get_json(db: Session, key: str, default: dict) -> dict:
    row = db.scalar(select(SystemConfig).where(SystemConfig.config_key == key))
    if row is None:
        return dict(default)
    try:
        return json.loads(row.config_value)
    except json.JSONDecodeError:
        return dict(default)


def _set_json(db: Session, key: str, value: dict, description: str | None = None) -> dict:
    row = db.scalar(select(SystemConfig).where(SystemConfig.config_key == key))
    if row is None:
        db.add(SystemConfig(config_key=key, config_value=json.dumps(value, ensure_ascii=False), description=description))
    else:
        row.config_value = json.dumps(value, ensure_ascii=False)
        if description is not None:
            row.description = description
    db.commit()
    return value


@router.get("/rules")
def get_rules(db: Session = Depends(get_db)):
    return _get_json(db, "rules", DEFAULT_RULES)


@router.put("/rules")
def put_rules(payload: dict, db: Session = Depends(get_db), _: None = Depends(require_permission("config:manage"))):
    merged = {**DEFAULT_RULES, **payload}
    return _set_json(db, "rules", merged, "排课规则")


@router.get("/switches")
def get_switches(db: Session = Depends(get_db)):
    return _get_json(db, "switches", DEFAULT_SWITCHES)


@router.put("/switches")
def put_switches(payload: dict, db: Session = Depends(get_db), _: None = Depends(require_permission("config:manage"))):
    merged = {**DEFAULT_SWITCHES, **payload}
    return _set_json(db, "switches", merged, "功能开关")
