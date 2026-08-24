from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext
import secrets

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """BR-10: hash mật khẩu bằng bcrypt trước khi lưu."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


def create_token(subject: str, expires_delta: timedelta, extra_claims: dict | None = None) -> str:
    to_encode = {"sub": subject, "exp": datetime.now(timezone.utc) + expires_delta}
    if extra_claims:
        to_encode.update(extra_claims)
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(admin_id: int, role: str, token_version: int = 0) -> str:
    return create_token(
        subject=str(admin_id),
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        extra_claims={"role": role, "type": "access", "ver": token_version},
    )


def create_refresh_token(admin_id: int, token_version: int = 0, jti: str | None = None) -> tuple[str, str]:
    jti = jti or secrets.token_urlsafe(24)
    return create_token(
        subject=str(admin_id),
        expires_delta=timedelta(days=settings.refresh_token_expire_days),
        extra_claims={"type": "refresh", "ver": token_version, "jti": jti},
    ), jti


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None
