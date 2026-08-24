from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class FaceEmbedding(Base):
    __tablename__ = "face_embedding"
    __table_args__ = (
        CheckConstraint(
            "(user_id IS NOT NULL AND visitor_id IS NULL) OR "
            "(user_id IS NULL AND visitor_id IS NOT NULL)",
            name="chk_embedding_subject",
        ),
    )

    embedding_id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("user.user_id"), nullable=True)
    visitor_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("visitor.visitor_id"), nullable=True)
    embedding_vector: Mapped[list[float]] = mapped_column(Vector(512), nullable=False)
    source_image_path: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
