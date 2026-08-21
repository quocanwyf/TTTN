"""FastAPI dependencies dùng chung: xác thực Bearer JWT + RBAC (FR-14)."""

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import ApiError
from app.core.security import decode_token
from app.models.admin import Admin

_bearer_scheme = HTTPBearer(auto_error=False)

_UNAUTHORIZED = ApiError(status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED", "Token không hợp lệ")


def get_current_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> Admin:
    if credentials is None:
        raise _UNAUTHORIZED
    payload = decode_token(credentials.credentials)
    if payload is None or payload.get("type") != "access":
        raise _UNAUTHORIZED

    admin = db.get(Admin, int(payload["sub"]))
    if admin is None or not admin.is_active or int(payload.get("ver", 0)) != admin.token_version:
        raise _UNAUTHORIZED
    return admin


def require_roles(*roles: str):
    def _check(admin: Admin = Depends(get_current_admin)) -> Admin:
        if admin.role not in roles:
            raise ApiError(
                status.HTTP_403_FORBIDDEN, "FORBIDDEN", "Bạn không có quyền thực hiện thao tác này"
            )
        return admin

    return _check
