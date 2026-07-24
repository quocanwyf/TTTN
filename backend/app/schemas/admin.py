from pydantic import BaseModel, Field

from app.schemas.common import EMAIL_PATTERN


class AdminCreateRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=8)
    email: str = Field(max_length=100, pattern=EMAIL_PATTERN)
    full_name: str = Field(min_length=1, max_length=100)
    role: str = Field(pattern="^(super_admin|staff)$")


class AdminStatusRequest(BaseModel):
    is_active: bool
