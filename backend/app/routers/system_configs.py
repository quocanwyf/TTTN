"""Nhóm 7 — System Config (docs/07-RestApi.md mục 7).

GET /system-configs đã cài đặt thật (đọc từ DB, đã seed sẵn ở db/init/001_schema.sql)
để làm smoke test end-to-end FastAPI -> SQLAlchemy -> PostgreSQL ngay ở Giai đoạn 1.
PUT (ghi) để ở Giai đoạn 5 vì cần RBAC super_admin (Giai đoạn 3) trước.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.system_config import SystemConfig

router = APIRouter(prefix="/system-configs", tags=["System Config"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 5"


@router.get("")
def list_system_configs(db: Session = Depends(get_db)):
    configs = db.scalars(select(SystemConfig)).all()
    return {
        "data": [
            {
                "config_key": c.config_key,
                "config_value": c.config_value,
                "description": c.description,
                "updated_at": c.updated_at,
            }
            for c in configs
        ]
    }


@router.put("/{config_key}")
def update_system_config(config_key: str):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
