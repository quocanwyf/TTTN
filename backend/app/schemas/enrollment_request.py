from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class EnrollmentRequestCreate(BaseModel):
    full_name: str = Field(..., max_length=100)
    user_code: str = Field(..., max_length=30)
    email: str | None = Field(None, max_length=100)
    phone: str | None = Field(None, max_length=20)
    role: str = Field("resident", pattern="^(resident|staff|contractor)$")

class EnrollmentRequestImageResponse(BaseModel):
    image_id: int
    image_path: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class EnrollmentRequestResponse(BaseModel):
    request_id: int
    full_name: str
    user_code: str
    email: str | None
    phone: str | None
    role: str
    status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime
    images: list[EnrollmentRequestImageResponse] = []
    model_config = ConfigDict(from_attributes=True)

class EnrollmentRequestReview(BaseModel):
    action: str = Field(..., pattern="^(APPROVE|REJECT)$")
    notes: str | None = Field(None, max_length=255)
