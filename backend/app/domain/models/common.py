from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class DomainModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class ErrorPayload(DomainModel):
    error_code: str
    message: str
    details: dict[str, Any] | None = None


class TimestampedModel(DomainModel):
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class IdModel(DomainModel):
    session_id: UUID = Field(default_factory=uuid4)
