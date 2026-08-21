from pydantic import BaseModel, Field, model_validator

from app.schemas.common import EMAIL_PATTERN

USER_ROLE_ENUM = ("resident", "staff", "contractor")


class UserUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, max_length=100, pattern=EMAIL_PATTERN)
    role: str | None = Field(default=None, pattern="^(resident|staff|contractor)$")

    @model_validator(mode="after")
    def _at_least_one_field(self):
        if self.full_name is None and self.email is None and self.role is None:
            raise ValueError("Cần ít nhất 1 trường để cập nhật")
        return self
