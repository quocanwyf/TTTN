import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.errors import register_error_handlers
from app.core.logging_security import install_sensitive_query_filter
from app.routers import (
    access_logs,
    admins,
    auth,
    benchmarks,
    cameras,
    evaluations,
    realtime_ws,
    recognition,
    system_configs,
    unknown_logs,
    users,
    visitors,
    enrollment_requests,
    dashboard_stats,
    hardware,
    invitations,
    media,
)
from app.services.matching import embedding_cache
from app.services.retention import run_retention_loop
from app.services.notifications import telegram_notifier

logger = logging.getLogger(__name__)
install_sensitive_query_filter()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Fail-fast (AC#8, docs/01-Requirement.md): tải model + embedding cache NGAY khi
    khởi động, không đợi đến request/kết nối WS đầu tiên — nếu model load lỗi (thiếu
    checkpoint/sai đường dẫn), server phải sập kèm log rõ ràng thay vì chạy ở trạng thái
    model rỗng."""
    from app.services.face_pipeline import get_face_app

    if settings.demo_mode and settings.jwt_secret_key == "CHANGE_ME_DEV_ONLY_SECRET":
        raise RuntimeError("DEMO_MODE yêu cầu JWT_SECRET_KEY riêng, không được dùng secret mặc định")

    try:
        get_face_app()
    except Exception:
        logger.critical("Model load fail — dừng khởi động server (fail-fast, xem AC#8)", exc_info=True)
        raise

    db = SessionLocal()
    try:
        embedding_cache.reload(db)
    except Exception:
        logger.exception("Không load được embedding cache lúc khởi động (DB có thể chưa sẵn sàng) — sẽ thử lại khi có kết nối WS đầu tiên")
    finally:
        db.close()

    retention_task = asyncio.create_task(run_retention_loop(SessionLocal))
    await telegram_notifier.start()
    try:
        yield
    finally:
        retention_task.cancel()
        await telegram_notifier.stop()


app = FastAPI(
    title="Smart Access Control",
    description="Backend nhận diện khuôn mặt và quản lý vào ra",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_error_handlers(app)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(admins.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(access_logs.router, prefix=API_PREFIX)
app.include_router(unknown_logs.router, prefix=API_PREFIX)
app.include_router(cameras.router, prefix=API_PREFIX)
app.include_router(system_configs.router, prefix=API_PREFIX)
app.include_router(evaluations.router, prefix=API_PREFIX)
app.include_router(benchmarks.router, prefix=API_PREFIX)
app.include_router(recognition.router, prefix=API_PREFIX)
app.include_router(visitors.router, prefix=API_PREFIX)
app.include_router(enrollment_requests.router, prefix=API_PREFIX)
app.include_router(dashboard_stats.router, prefix=API_PREFIX)
app.include_router(realtime_ws.router, prefix=API_PREFIX)
app.include_router(hardware.router) # Router bắt trực tiếp ở /upload
app.include_router(invitations.router, prefix=API_PREFIX)
app.include_router(media.router, prefix=API_PREFIX)

os.makedirs(settings.media_root, exist_ok=True)


@app.get("/health", tags=["Health"])
def health_check():
    """Giai đoạn 5 — mở rộng smoke test Giai đoạn 1 để phản ánh AC#8 (DB down phải
    trả lỗi có kiểm soát): kiểm tra kết nối DB thật thay vì chỉ trả "ok" cố định."""
    from sqlalchemy import text

    from app.core.database import SessionLocal

    db_status = "ok"
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        logger.warning("Health check: DB không phản hồi", exc_info=True)
        db_status = "down"
    finally:
        db.close()

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "database": db_status,
        "model_loaded": True,
    }
