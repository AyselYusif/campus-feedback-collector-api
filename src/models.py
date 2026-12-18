"""Public request, response and error schemas."""
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class Category(StrEnum):
    service = "service"
    event = "event"
    platform = "platform"
    other = "other"

class FeedbackInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: Category
    rating: Annotated[int, Field(strict=True, ge=1, le=5)]
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]

class Feedback(BaseModel):
    id: int
    owner_id: str
    category: Category
    rating: int
    message: str
    created_at: str

class FeedbackList(BaseModel):
    items: list[Feedback]
    limit: int
    offset: int

class Health(BaseModel):
    status: str

class ErrorDetail(BaseModel):
    code: str
    message: str

class ErrorEnvelope(BaseModel):
    error: ErrorDetail
