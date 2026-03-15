from pydantic import BaseModel, Field
from typing import Optional, Generic, TypeVar
from uuid import UUID
from datetime import datetime
from enum import Enum

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int = 1
    page_size: int = 20


class ErrorResponse(BaseModel):
    detail: str
    error_code: str | None = None


class Warning(BaseModel):
    type: str
    service: str | None = None
    message: str
    cache_age_hours: int | None = None


class PropertyTargetSchema(BaseModel):
    property_type: str
    direction: str  # minimize, maximize, target
    target_value: float
    tolerance_low: float | None = None
    tolerance_high: float | None = None
    unit: str = ""
    priority_weight: float = 1.0


class SessionStatusEnum(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class SessionResponse(BaseModel):
    session_id: UUID
    session_type: str
    status: SessionStatusEnum
    started_at: datetime
    completed_at: datetime | None = None


class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str
    version: str = "0.1.0"
