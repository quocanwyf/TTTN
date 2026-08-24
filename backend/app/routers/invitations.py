import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_roles
from app.core.errors import ApiError
from app.models.admin import Admin
from app.models.enrollment_request import EnrollmentInvitation
from app.models.user import User

router = APIRouter(prefix="/enrollment-invitations", tags=["Enrollment Invitations"])


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def invitation_state(row: EnrollmentInvitation, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    if row.is_revoked:
        return "REVOKED"
    if row.used_at is not None:
        return "USED"
    if row.expires_at <= now:
        return "EXPIRED"
    return "ACTIVE"


def public_payload(row: EnrollmentInvitation) -> dict:
    return {"full_name": row.full_name, "user_code": row.user_code, "role": row.role,
            "phone": row.phone, "email": row.email, "expires_at": row.expires_at}


class InvitationCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=100)
    user_code: str = Field(min_length=1, max_length=30)
    role: str = Field(pattern="^(resident|staff|contractor)$")
    phone: str | None = Field(None, max_length=20)
    email: str | None = Field(None, max_length=100)
    expires_in_hours: int = Field(default=settings.invitation_expire_hours, ge=1, le=168)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_invitation(payload: InvitationCreate, db: Session = Depends(get_db),
                      admin: Admin = Depends(require_roles("super_admin", "staff"))):
    if db.scalar(select(User.user_id).where(User.user_code == payload.user_code)):
        raise ApiError(409, "DUPLICATE_USER_CODE", "Mã người dùng đã tồn tại")
    token = secrets.token_urlsafe(32)
    row = EnrollmentInvitation(token_hash=token_hash(token), full_name=payload.full_name.strip(),
        user_code=payload.user_code.strip(), role=payload.role, phone=payload.phone, email=payload.email,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=payload.expires_in_hours), created_by=admin.admin_id)
    db.add(row); db.commit(); db.refresh(row)
    return {"invitation_id": row.invitation_id, "token": token, "expires_at": row.expires_at}


@router.get("")
def list_invitations(db: Session = Depends(get_db), admin: Admin = Depends(require_roles("super_admin", "staff"))):
    rows = db.scalars(select(EnrollmentInvitation).order_by(EnrollmentInvitation.created_at.desc())).all()
    return {"data": [{"invitation_id": r.invitation_id, **public_payload(r), "status": invitation_state(r),
                       "created_at": r.created_at} for r in rows]}


@router.post("/{invitation_id}/revoke")
def revoke_invitation(invitation_id: int, db: Session = Depends(get_db),
                      admin: Admin = Depends(require_roles("super_admin", "staff"))):
    row = db.get(EnrollmentInvitation, invitation_id)
    if row is None: raise ApiError(404, "INVITATION_NOT_FOUND", "Không tìm thấy lời mời")
    if row.used_at is not None: raise ApiError(409, "INVITATION_USED", "Lời mời đã được sử dụng")
    row.is_revoked = True; db.commit()
    return {"invitation_id": invitation_id, "status": "REVOKED"}


@router.get("/verify/{token}")
def verify_invitation(token: str, db: Session = Depends(get_db)):
    row = db.scalar(select(EnrollmentInvitation).where(EnrollmentInvitation.token_hash == token_hash(token)))
    if row is None or invitation_state(row) != "ACTIVE":
        raise ApiError(410, "INVITATION_INVALID", "Lời mời không hợp lệ hoặc đã hết hạn")
    return public_payload(row)
