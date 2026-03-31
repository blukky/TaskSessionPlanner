from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.domain.enums.session_status import SessionStatus
from app.domain.models.session import ConfirmActionsPayload, SessionCreatePayload, SessionState


class SessionCreateRequest(SessionCreatePayload):
    model_config = ConfigDict(extra="forbid")


class SessionCreateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    status: SessionStatus


class SessionAnalyzeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    status: SessionStatus


class SessionConfirmRequest(ConfirmActionsPayload):
    model_config = ConfigDict(extra="forbid")


class SessionResponse(SessionState):
    model_config = ConfigDict(extra="forbid")
