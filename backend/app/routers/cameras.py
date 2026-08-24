"""Nhóm 6 — Camera (docs/07-RestApi.md mục 6).

GET /cameras đã cài đặt thật (đọc từ DB) để làm smoke test end-to-end
FastAPI -> SQLAlchemy -> PostgreSQL ngay ở Giai đoạn 1 (Setup).

Phase 1.3 (Thương mại hoá): bổ sung POST / PUT / DELETE cho Camera CRUD,
chỉ super_admin được phép tạo / sửa / xóa thiết bị.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.camera import Camera

router = APIRouter(prefix="/cameras", tags=["Camera"])


# ── Schemas ─────────────────────────────────────────────────────────────────

class CameraOut(BaseModel):
    camera_id: int
    camera_name: str
    location: str | None
    connection_string: str
    status: str
    last_heartbeat: datetime | None
    updated_at: datetime

    model_config = {"from_attributes": True}


class CameraCreate(BaseModel):
    camera_name: str = Field(..., min_length=1, max_length=50)
    location: str | None = Field(None, max_length=100)
    connection_string: str = Field(..., min_length=1, max_length=255,
                                   description="Địa chỉ IP/RTSP/stream index (ví dụ: '0', 'rtsp://...')")


class CameraUpdate(BaseModel):
    camera_name: str | None = Field(None, min_length=1, max_length=50)
    location: str | None = Field(None, max_length=100)
    connection_string: str | None = Field(None, min_length=1, max_length=255)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _to_out(c: Camera) -> dict:
    return {
        "camera_id": c.camera_id,
        "camera_name": c.camera_name,
        "location": c.location,
        "connection_string": c.connection_string,
        "status": c.status,
        "last_heartbeat": c.last_heartbeat,
        "updated_at": c.updated_at,
    }


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("")
def list_cameras(db: Session = Depends(get_db), admin=Depends(require_roles("super_admin", "staff"))):
    """Danh sách camera yêu cầu đăng nhập; connection string chỉ Super Admin được xem."""
    cameras = db.scalars(select(Camera)).all()
    rows = [_to_out(c) for c in cameras]
    if admin.role != "super_admin":
        for row in rows:
            row.pop("connection_string", None)
    return {"data": rows}


@router.post("", status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(require_roles("super_admin"))])
def create_camera(body: CameraCreate, db: Session = Depends(get_db)):
    """Tạo camera mới. Chỉ super_admin."""
    cam = Camera(
        camera_name=body.camera_name,
        location=body.location,
        connection_string=body.connection_string,
        status="OFFLINE",
    )
    db.add(cam)
    db.commit()
    db.refresh(cam)
    return _to_out(cam)


@router.put("/{camera_id}",
            dependencies=[Depends(require_roles("super_admin"))])
def update_camera(camera_id: int, body: CameraUpdate, db: Session = Depends(get_db)):
    """Cập nhật thông tin camera. Chỉ super_admin. Không cho sửa status/heartbeat."""
    cam = db.get(Camera, camera_id)
    if cam is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera không tồn tại")

    if body.camera_name is not None:
        cam.camera_name = body.camera_name
    if body.location is not None:
        cam.location = body.location
    if body.connection_string is not None:
        cam.connection_string = body.connection_string
    cam.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(cam)
    return _to_out(cam)


@router.delete("/{camera_id}", status_code=status.HTTP_204_NO_CONTENT,
               dependencies=[Depends(require_roles("super_admin"))])
def delete_camera(camera_id: int, db: Session = Depends(get_db)):
    """Xóa camera. Chỉ super_admin. Không thể xóa camera đang ONLINE."""
    cam = db.get(Camera, camera_id)
    if cam is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera không tồn tại")
    if cam.status == "ONLINE":
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Không thể xóa camera đang ONLINE — hãy ngắt kết nối trước",
        )
    db.delete(cam)
    db.commit()
