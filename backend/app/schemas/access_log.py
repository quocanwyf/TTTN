from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class ManualAccessLogRequest(BaseModel):
    """FR-16/UC-23 — hiệu chỉnh thủ công direction desync (docs/07-RestApi.md 4.5)."""

    user_id: int | None = None
    visitor_id: int | None = None
    direction: str = Field(pattern="^(IN|OUT)$")
    event_time: datetime | None = Field(default=None, description="Mặc định now() nếu bỏ trống")
    note: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validate_subject(self):
        if (self.user_id is None) == (self.visitor_id is None):
            raise ValueError("Phải chọn đúng một người dùng hoặc khách")
        return self
