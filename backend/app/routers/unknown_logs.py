"""Nhóm 5 — Unknown Log (docs/07-RestApi.md mục 5). Giai đoạn 4."""

import os
from datetime import date, datetime, time

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_admin, require_roles
from app.core.errors import ApiError
from app.models.admin import Admin
from app.models.unknown_log import UnknownLog
from app.schemas.unknown_log import ReviewUnknownLogRequest

router = APIRouter(prefix="/unknown-logs", tags=["Unknown Log"])


@router.get("")
def list_unknown_logs(
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
    is_reviewed: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    if date_from is not None and date_to is not None and date_from > date_to:
        raise ApiError(status.HTTP_400_BAD_REQUEST, "INVALID_DATE_RANGE", "Khoảng thời gian không hợp lệ")

    query = select(UnknownLog)
    if date_from is not None:
        query = query.where(UnknownLog.captured_at >= datetime.combine(date_from, time.min))
    if date_to is not None:
        query = query.where(UnknownLog.captured_at <= datetime.combine(date_to, time.max))
    if is_reviewed is not None:
        query = query.where(UnknownLog.is_reviewed == is_reviewed)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(
        query.order_by(UnknownLog.captured_at.desc()).offset((page - 1) * limit).limit(limit)
    ).all()

    return {
        "data": [
            {
                "unknown_log_id": log.unknown_log_id,
                "image_url": f"/media/{log.image_path}",
                "captured_at": log.captured_at,
                "camera_id": log.camera_id,
                "max_similarity_score": log.max_similarity_score,
                "is_reviewed": log.is_reviewed,
            }
            for log in rows
        ],
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.patch("/{unknown_log_id}")
def mark_reviewed(
    unknown_log_id: int,
    payload: ReviewUnknownLogRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    log = db.get(UnknownLog, unknown_log_id)
    if log is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "UNKNOWN_LOG_NOT_FOUND", "Không tìm thấy log")

    log.is_reviewed = payload.is_reviewed
    db.commit()
    return {"unknown_log_id": log.unknown_log_id, "is_reviewed": log.is_reviewed}


@router.delete("/{unknown_log_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_unknown_log(
    unknown_log_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin")),
):
    """BR-11 — xóa cả file ảnh vật lý lẫn bản ghi DB."""
    log = db.get(UnknownLog, unknown_log_id)
    if log is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "UNKNOWN_LOG_NOT_FOUND", "Không tìm thấy log")

    abs_path = os.path.join(settings.media_root, log.image_path)
    if os.path.exists(abs_path):
        os.remove(abs_path)

    db.delete(log)
    db.commit()
    return None
