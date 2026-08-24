"""Nhóm 2 — Admin Management (docs/07-RestApi.md mục 2). Chỉ Super Admin (FR-14)."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.core.errors import ApiError
from app.core.security import hash_password
from app.models.admin import Admin
from app.models.audit_log import AuditLog
from app.schemas.admin import AdminCreateRequest, AdminStatusRequest

router = APIRouter(prefix="/admins", tags=["Admin Management"])


@router.get("", dependencies=[Depends(require_roles("super_admin"))])
def list_admins(
    role: str | None = Query(default=None, pattern="^(super_admin|staff)$"),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = select(Admin)
    if role is not None:
        query = query.where(Admin.role == role)
    if is_active is not None:
        query = query.where(Admin.is_active == is_active)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Admin.admin_id).offset((page - 1) * limit).limit(limit)).all()

    return {
        "data": [
            {
                "admin_id": a.admin_id,
                "username": a.username,
                "full_name": a.full_name,
                "role": a.role,
                "is_active": a.is_active,
                "must_change_password": a.must_change_password,
            }
            for a in rows
        ],
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.get("/audit-logs", dependencies=[Depends(require_roles("super_admin"))])
def list_audit_logs(limit: int = Query(default=100, ge=1, le=500), db: Session = Depends(get_db)):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)).all()
    return {"data": [{column.name: getattr(row, column.name) for column in AuditLog.__table__.columns} for row in rows]}


@router.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles("super_admin"))])
def create_admin(payload: AdminCreateRequest, db: Session = Depends(get_db)):
    if db.query(Admin).filter(Admin.username == payload.username).first() is not None:
        raise ApiError(status.HTTP_409_CONFLICT, "DUPLICATE_USERNAME", "Username đã tồn tại")
    if db.query(Admin).filter(Admin.email == payload.email).first() is not None:
        raise ApiError(status.HTTP_409_CONFLICT, "DUPLICATE_EMAIL", "Email đã tồn tại")

    admin = Admin(
        username=payload.username,
        password_hash=hash_password(payload.password),
        email=payload.email,
        full_name=payload.full_name,
        role=payload.role,
        must_change_password=True,
    )
    db.add(admin)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ApiError(status.HTTP_409_CONFLICT, "DUPLICATE_USERNAME", "Username hoặc email đã tồn tại")
    db.refresh(admin)

    return {
        "admin_id": admin.admin_id,
        "username": admin.username,
        "role": admin.role,
        "is_active": admin.is_active,
        "created_at": admin.created_at,
    }


@router.patch("/{admin_id}/status")
def toggle_admin_status(
    admin_id: int,
    payload: AdminStatusRequest,
    current: Admin = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    if admin_id == current.admin_id:
        raise ApiError(
            status.HTTP_403_FORBIDDEN, "CANNOT_DISABLE_SELF", "Không thể tự khóa tài khoản của chính mình"
        )

    admin = db.get(Admin, admin_id)
    if admin is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "ADMIN_NOT_FOUND", "Không tìm thấy tài khoản quản trị")

    admin.is_active = payload.is_active
    db.commit()
    db.refresh(admin)

    return {"admin_id": admin.admin_id, "is_active": admin.is_active, "updated_at": admin.updated_at}
