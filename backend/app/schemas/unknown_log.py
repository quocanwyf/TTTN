from pydantic import BaseModel


class ReviewUnknownLogRequest(BaseModel):
    is_reviewed: bool
