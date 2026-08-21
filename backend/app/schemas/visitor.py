from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class VisitorCreateRequest(BaseModel):
    full_name: str = Field(..., max_length=100)
    phone: str | None = Field(None, max_length=20)
    host_user_id: int | None = None
    valid_from: datetime | None = None
    valid_until: datetime


class VisitorUpdateRequest(BaseModel):
    full_name: str | None = Field(None, max_length=100)
    phone: str | None = Field(None, max_length=20)
    host_user_id: int | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None


class VisitorResponse(BaseModel):
    visitor_id: int
    full_name: str
    phone: str | None
    host_user_id: int | None
    host_name: str | None = None  # To be filled by router
    valid_from: datetime
    valid_until: datetime
    created_at: datetime
    created_by: int
    embeddings_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class EnrollVisitorResult(BaseModel):
    visitor_id: int
    full_name: str
    valid_until: datetime
    embeddings_created: int
    rejected_images: list[dict[str, str]]
