"""Nhóm 1 — Authentication (docs/07-RestApi.md mục 1).

Giai đoạn 3: login/refresh/logout/change-password triển khai đầy đủ (JWT + bcrypt, FR-14).
forgot-password/reset-password (qua email) BỎ theo docs/08-ExecutionPlan.md "Nguyên tắc cắt
khi thiếu thời gian" mục 1 — ngoài phạm vi bắt buộc, giữ nguyên 501.

Logout: docs/06-Database.md ghi chú blacklist refresh token phía server là "hướng phát triển",
không bắt buộc — endpoint chỉ yêu cầu access token còn hiệu lực, client tự xóa token.
"""

from fastapi import APIRouter, Depends, HTTPException, status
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
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    RefreshRequest,
    RefreshResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

_NOT_IMPLEMENTED = "Chưa triển khai — ngoài phạm vi Giai đoạn 3 (xem docs/08-ExecutionPlan.md, nguyên tắc cắt mục 1)"


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter(Admin.username == payload.username).first()
    if admin is None or not verify_password(payload.password, admin.password_hash):
        raise ApiError(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "Sai tên đăng nhập hoặc mật khẩu")
    if not admin.is_active:
        raise ApiError(status.HTTP_403_FORBIDDEN, "ACCOUNT_DISABLED", "Tài khoản đã bị vô hiệu hóa")

    return LoginResponse(
        access_token=create_access_token(admin.admin_id, admin.role),
        refresh_token=create_refresh_token(admin.admin_id),
        expires_in=settings.access_token_expire_minutes * 60,
        admin={
            "admin_id": admin.admin_id,
            "username": admin.username,
            "full_name": admin.full_name,
            "role": admin.role,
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
    if admin is None or not admin.is_active:
        raise ApiError(
            status.HTTP_401_UNAUTHORIZED, "INVALID_REFRESH_TOKEN", "Refresh token không hợp lệ hoặc đã hết hạn"
        )

    return RefreshResponse(
        access_token=create_access_token(admin.admin_id, admin.role),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: LogoutRequest, admin: Admin = Depends(get_current_admin)):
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
    db.commit()
    return None


@router.post("/forgot-password")
def forgot_password():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
