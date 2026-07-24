from datetime import datetime

from pydantic import BaseModel, Field


class ManualAccessLogRequest(BaseModel):
    """FR-16/UC-23 — hiệu chỉnh thủ công direction desync (docs/07-RestApi.md 4.5)."""

    user_id: int
    direction: str = Field(pattern="^(IN|OUT)$")
    event_time: datetime | None = Field(default=None, description="Mặc định now() nếu bỏ trống")
    note: str | None = Field(default=None, max_length=255)
