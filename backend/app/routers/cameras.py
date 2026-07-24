"""Nhóm 6 — Camera (docs/07-RestApi.md mục 6).

GET /cameras đã cài đặt thật (đọc từ DB) để làm smoke test end-to-end
FastAPI -> SQLAlchemy -> PostgreSQL ngay ở Giai đoạn 1 (Setup).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.camera import Camera

router = APIRouter(prefix="/cameras", tags=["Camera"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 5"


@router.get("")
def list_cameras(db: Session = Depends(get_db)):
    cameras = db.scalars(select(Camera)).all()
    return {
        "data": [
            {
                "camera_id": c.camera_id,
                "camera_name": c.camera_name,
                "location": c.location,
                "status": c.status,
                "last_heartbeat": c.last_heartbeat,
            }
            for c in cameras
        ]
    }


@router.patch("/{camera_id}")
def update_camera(camera_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
