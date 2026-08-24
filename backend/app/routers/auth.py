"""Nhóm 1 — Authentication (docs/07-RestApi.md mục 1).

Giai đoạn 3: login/refresh/logout/change-password triển khai đầy đủ (JWT + bcrypt, FR-14).
forgot-password/reset-password (qua email) BỎ theo docs/08-ExecutionPlan.md "Nguyên tắc cắt
khi thiếu thời gian" mục 1 — ngoài phạm vi bắt buộc, giữ nguyên 501.

Logout: docs/06-Database.md ghi chú blacklist refresh token phía server là "hướng phát triển",
không bắt buộc — endpoint chỉ yêu cầu access token còn hiệu lực, client tự xóa token.
"""

import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.core.errors import ApiError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.core.config import settings
from app.models.admin import Admin
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    RefreshRequest,
    RefreshResponse,
    ResetPasswordRequest,
)
from app.models.audit_log import AuditLog
from app.models.password_reset_token import PasswordResetToken
from app.models.refresh_session import RefreshSession
from app.services.email_delivery import password_reset_email_sender

router = APIRouter(prefix="/auth", tags=["Authentication"])

logger = logging.getLogger(__name__)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _issue_refresh_session(db: Session, admin: Admin) -> tuple[str, str]:
    token, jti = create_refresh_token(admin.admin_id, admin.token_version)
    digest = _digest(jti)
    db.add(RefreshSession(
        admin_id=admin.admin_id, jti_hash=digest,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
    ))
    return token, digest


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter(Admin.username == payload.username).first()
    if admin is None or not verify_password(payload.password, admin.password_hash):
        raise ApiError(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "Sai tên đăng nhập hoặc mật khẩu")
    if not admin.is_active:
        raise ApiError(status.HTTP_403_FORBIDDEN, "ACCOUNT_DISABLED", "Tài khoản đã bị vô hiệu hóa")

    refresh_token, _ = _issue_refresh_session(db, admin)
    db.add(AuditLog(admin_id=admin.admin_id, action="AUTH_LOGIN"))
    db.commit()
    return LoginResponse(
        access_token=create_access_token(admin.admin_id, admin.role, admin.token_version),
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
        admin={
            "admin_id": admin.admin_id,
            "username": admin.username,
            "full_name": admin.full_name,
            "role": admin.role,
            "must_change_password": admin.must_change_password,
        },
    )


@router.post("/refresh", response_model=RefreshResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    data = decode_token(payload.refresh_token)
    if data is None or data.get("type") != "refresh":
        raise ApiError(
            status.HTTP_401_UNAUTHORIZED, "INVALID_REFRESH_TOKEN", "Refresh token không hợp lệ hoặc đã hết hạn"
        )

    admin = db.get(Admin, int(data["sub"]))
    session = db.query(RefreshSession).filter(RefreshSession.jti_hash == _digest(str(data.get("jti", "")))).first()
    if admin is None or not admin.is_active or int(data.get("ver", -1)) != admin.token_version or session is None or session.is_revoked or session.expires_at <= datetime.now(timezone.utc):
        raise ApiError(
            status.HTTP_401_UNAUTHORIZED, "INVALID_REFRESH_TOKEN", "Refresh token không hợp lệ hoặc đã hết hạn"
        )

    next_token, next_hash = _issue_refresh_session(db, admin)
    session.is_revoked = True
    session.revoked_at = datetime.now(timezone.utc)
    session.replaced_by_hash = next_hash
    db.add(AuditLog(admin_id=admin.admin_id, action="AUTH_REFRESH_ROTATED"))
    db.commit()
    return RefreshResponse(
        access_token=create_access_token(admin.admin_id, admin.role, admin.token_version),
        refresh_token=next_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: LogoutRequest, admin: Admin = Depends(get_current_admin), db: Session = Depends(get_db)):
    data = decode_token(payload.refresh_token)
    if data and data.get("type") == "refresh":
        row = db.query(RefreshSession).filter(RefreshSession.jti_hash == _digest(str(data.get("jti", "")))).first()
        if row is not None:
            row.is_revoked = True; row.revoked_at = datetime.now(timezone.utc)
    db.add(AuditLog(admin_id=admin.admin_id, action="AUTH_LOGOUT")); db.commit()
    return None


@router.patch("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: ChangePasswordRequest,
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.old_password, admin.password_hash):
        raise ApiError(status.HTTP_400_BAD_REQUEST, "WRONG_OLD_PASSWORD", "Mật khẩu cũ không đúng")
    if payload.new_password == payload.old_password:
        raise ApiError(
            status.HTTP_400_BAD_REQUEST, "VALIDATION_ERROR", "Mật khẩu mới phải khác mật khẩu cũ"
        )

    admin.password_hash = hash_password(payload.new_password)
    admin.must_change_password = False
    admin.token_version += 1
    db.execute(update(RefreshSession).where(RefreshSession.admin_id == admin.admin_id).values(is_revoked=True, revoked_at=datetime.now(timezone.utc)))
    db.add(AuditLog(admin_id=admin.admin_id, action="AUTH_PASSWORD_CHANGED"))
    db.commit()
    return None


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    admin = db.query(Admin).filter(Admin.email == payload.email).first()
    response = {"message": "Nếu email tồn tại, hướng dẫn đặt lại mật khẩu đã được tạo"}
    if admin is not None and admin.is_active:
        token = secrets.token_urlsafe(32)
        db.add(PasswordResetToken(admin_id=admin.admin_id, token_hash=_digest(token), expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.password_reset_expire_minutes)))
        db.add(AuditLog(admin_id=admin.admin_id, action="AUTH_PASSWORD_RESET_REQUESTED")); db.commit()
        if password_reset_email_sender.configured:
            background_tasks.add_task(password_reset_email_sender.send, admin.email, token)
        else:
            logger.warning("Password reset requested for admin_id=%s; SMTP delivery is disabled", admin.admin_id)
        if settings.password_reset_debug_return_token:
            response["reset_token"] = token
    return response


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    row = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == _digest(payload.token)).first()
    now = datetime.now(timezone.utc)
    if row is None or row.is_used or row.expires_at <= now:
        raise ApiError(410, "RESET_TOKEN_INVALID", "Token đặt lại mật khẩu không hợp lệ hoặc đã hết hạn")
    admin = db.get(Admin, row.admin_id)
    if admin is None or not admin.is_active:
        raise ApiError(410, "RESET_TOKEN_INVALID", "Token đặt lại mật khẩu không hợp lệ hoặc đã hết hạn")
    admin.password_hash = hash_password(payload.new_password); admin.must_change_password = False; admin.token_version += 1
    row.is_used = True
    db.execute(update(RefreshSession).where(RefreshSession.admin_id == admin.admin_id).values(is_revoked=True, revoked_at=now))
    db.add(AuditLog(admin_id=admin.admin_id, action="AUTH_PASSWORD_RESET_COMPLETED")); db.commit()
