import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.errors import register_error_handlers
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
)

app = FastAPI(
    title="Hệ thống điểm danh & kiểm soát ra vào bằng nhận dạng khuôn mặt",
    version="0.1.0",
    description="API backend — xem docs/07-RestApi.md cho đặc tả đầy đủ.",
)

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
app.include_router(realtime_ws.router, prefix=API_PREFIX)

os.makedirs(settings.media_root, exist_ok=True)
app.mount("/media", StaticFiles(directory=settings.media_root), name="media")


@app.get("/health", tags=["Health"])
def health_check():
    """Smoke test Giai đoạn 1: xác nhận service sống (chưa kiểm tra kết nối DB)."""
    return {"status": "ok"}
