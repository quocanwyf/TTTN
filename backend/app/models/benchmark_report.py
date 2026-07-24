from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class BenchmarkReport(Base):
    __tablename__ = "benchmark_report"

    benchmark_id: Mapped[int] = mapped_column(primary_key=True)
    report_name: Mapped[str] = mapped_column(String(100), nullable=False)
    evaluation_ids: Mapped[list] = mapped_column(JSONB, nullable=False)
    created_by: Mapped[int] = mapped_column(BigInteger, ForeignKey("admin.admin_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
