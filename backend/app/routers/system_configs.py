"""Nhóm 7 — System Config (docs/07-RestApi.md mục 7).

GET /system-configs đã cài đặt thật (đọc từ DB, đã seed sẵn ở db/init/001_schema.sql)
để làm smoke test end-to-end FastAPI -> SQLAlchemy -> PostgreSQL ngay ở Giai đoạn 1.
PUT (ghi) để ở Giai đoạn 5 vì cần RBAC super_admin (Giai đoạn 3) trước.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin, require_roles
from app.core.errors import ApiError
from app.models.admin import Admin
from app.models.system_config import SystemConfig

router = APIRouter(prefix="/system-configs", tags=["System Config"])

class ConfigUpdate(BaseModel):
    config_value: str


CONFIG_RULES = {
    "matching_threshold": (float, 0.0, 1.0),
    "t_absence_seconds": (float, 0.5, 300.0),
    "cooldown_minutes": (float, 0.0, 1440.0),
    "unknown_retention_days": (int, 1, 3650),
    "unknown_cooldown_seconds": (float, 0.0, 86400.0),
    "cohort_z_threshold": (float, 0.0, 100.0),
}


@router.get("")
def list_system_configs(db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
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
def update_system_config(
    config_key: str,
    payload: ConfigUpdate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin")),
):
    config = db.get(SystemConfig, config_key)
    if config is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "CONFIG_NOT_FOUND", "Không tìm thấy cấu hình")
    raw = payload.config_value.strip()
    try:
        if config_key == "cohort_norm_enabled":
            if raw.lower() not in {"true", "false"}:
                raise ValueError
            normalized = raw.lower()
        elif config_key in CONFIG_RULES:
            parser, minimum, maximum = CONFIG_RULES[config_key]
            value = parser(raw)
            if not minimum <= value <= maximum:
                raise ValueError
            normalized = str(value)
        else:
            raise ValueError
    except (ValueError, TypeError):
        raise ApiError(status.HTTP_422_UNPROCESSABLE_ENTITY, "INVALID_CONFIG_VALUE", "Giá trị cấu hình không hợp lệ")
    config.config_value = normalized
    config.updated_at = datetime.now(timezone.utc)
    config.updated_by = admin.admin_id
    db.commit()
    db.refresh(config)
    return {"config_key": config.config_key, "config_value": config.config_value, "description": config.description, "updated_at": config.updated_at}
