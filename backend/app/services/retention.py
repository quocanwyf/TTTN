"""Giai đoạn 5 — Retention job: xóa UnknownLog quá hạn lưu trữ (AC mục 8, docs/01-Requirement.md
"Unknown lưu tối đa 30 ngày"). Chạy như 1 asyncio task nền trong lifespan FastAPI — không cần
thêm dependency scheduler (APScheduler) chỉ để chạy 1 job/ngày."""

import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.unknown_log import UnknownLog
from app.models.system_config import SystemConfig

logger = logging.getLogger(__name__)

DEFAULT_RETENTION_DAYS = 30
CHECK_INTERVAL_SECONDS = 6 * 3600


def purge_old_unknown_logs(db: Session, days: int | None = None) -> int:
    """Xóa cả file ảnh vật lý lẫn bản ghi DB cho UnknownLog cũ hơn `days` ngày. Trả về số lượng đã xóa."""
    if days is None:
        row = db.get(SystemConfig, "unknown_retention_days")
        try: days = max(1, int(row.config_value)) if row else DEFAULT_RETENTION_DAYS
        except (TypeError, ValueError): days = DEFAULT_RETENTION_DAYS
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    rows = db.scalars(select(UnknownLog).where(UnknownLog.captured_at < cutoff)).all()

    for row in rows:
        abs_path = os.path.join(settings.media_root, row.image_path)
        if os.path.exists(abs_path):
            os.remove(abs_path)
        db.delete(row)
    db.commit()

    if rows:
        logger.info("Retention job: đã xóa %d UnknownLog cũ hơn %d ngày", len(rows), days)
    return len(rows)


async def run_retention_loop(session_factory) -> None:
    """Vòng lặp nền: chạy purge ngay khi khởi động rồi lặp lại mỗi CHECK_INTERVAL_SECONDS.
    Bọc try/except quanh mỗi lần chạy để lỗi DB tạm thời (DB down) không giết task nền."""
    while True:
        try:
            db = session_factory()
            try:
                purge_old_unknown_logs(db)
            finally:
                db.close()
        except Exception:
            logger.exception("Retention job: lỗi khi chạy purge, sẽ thử lại ở chu kỳ sau")
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)
