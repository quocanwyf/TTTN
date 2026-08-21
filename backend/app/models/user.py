from datetime import datetime

from sqlalchemy import Boolean, BigInteger, CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

USER_ROLES = ("resident", "staff", "contractor")


class User(Base):
    __tablename__ = "user"
    __table_args__ = (
        CheckConstraint("role IN ('resident','staff','contractor')", name="ck_user_role"),
    )

    user_id: Mapped[int] = mapped_column(primary_key=True)
    user_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="resident")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("admin.admin_id"), nullable=False)
