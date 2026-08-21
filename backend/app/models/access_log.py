from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AccessLog(Base):
    """Immutable — chỉ INSERT (xem docs/06-Database.md mục 2.4). Không có thao tác UPDATE."""

    __tablename__ = "access_log"
    __table_args__ = (
        CheckConstraint("direction IN ('IN','OUT')", name="ck_accesslog_direction"),
        CheckConstraint("source IN ('AUTO','MANUAL')", name="ck_accesslog_source"),
    )

    access_log_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("user.user_id"), nullable=True)
    visitor_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("visitor.visitor_id"), nullable=True)
    event_time: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    direction: Mapped[str] = mapped_column(String(10), nullable=False)
    camera_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("camera.camera_id"), nullable=True)
    source: Mapped[str] = mapped_column(String(10), nullable=False, default="AUTO")
    created_by_admin: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("admin.admin_id"), nullable=True)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
