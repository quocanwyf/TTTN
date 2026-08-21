from datetime import datetime

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EnrollmentRequest(Base):
    __tablename__ = "enrollment_request"
    __table_args__ = (
        CheckConstraint("role IN ('resident','staff','contractor')", name="ck_enrollment_request_role"),
        CheckConstraint("status IN ('PENDING','APPROVED','REJECTED')", name="ck_enrollment_request_status"),
    )

    request_id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    user_code: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[str | None] = mapped_column(String(100), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="resident")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    images: Mapped[list["EnrollmentRequestImage"]] = relationship(back_populates="request", cascade="all, delete-orphan")


class EnrollmentInvitation(Base):
    __tablename__ = "enrollment_invitation"
    __table_args__ = (CheckConstraint("role IN ('resident','staff','contractor')", name="ck_enrollment_invitation_role"),)

    invitation_id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    user_code: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[str | None] = mapped_column(String(100), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("admin.admin_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class EnrollmentRequestImage(Base):
    __tablename__ = "enrollment_request_image"

    image_id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("enrollment_request.request_id", ondelete="CASCADE"))
    image_path: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    request: Mapped[EnrollmentRequest] = relationship(back_populates="images")
