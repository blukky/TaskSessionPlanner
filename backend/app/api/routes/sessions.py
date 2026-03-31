from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.dependencies import Container, get_container
from app.api.schemas.sessions import (
    SessionAnalyzeResponse,
    SessionConfirmRequest,
    SessionCreateRequest,
    SessionCreateResponse,
    SessionResponse,
)

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionCreateResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    payload: SessionCreateRequest,
    container: Container = Depends(get_container),
) -> SessionCreateResponse:
    session = container.orchestrator.create_session(payload)
    return SessionCreateResponse(session_id=session.session_id, status=session.status)


@router.post("/{session_id}/analyze", response_model=SessionAnalyzeResponse)
async def analyze_session(
    session_id: UUID,
    container: Container = Depends(get_container),
) -> SessionAnalyzeResponse:
    session = await container.orchestrator.analyze_session(session_id)
    return SessionAnalyzeResponse(session_id=session.session_id, status=session.status)


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(
    session_id: UUID,
    container: Container = Depends(get_container),
) -> SessionResponse:
    return SessionResponse.model_validate(container.session_service.get_session(session_id).model_dump(mode="json"))


@router.post("/{session_id}/confirm", response_model=SessionResponse)
async def confirm_session(
    session_id: UUID,
    payload: SessionConfirmRequest,
    container: Container = Depends(get_container),
) -> SessionResponse:
    session = await container.orchestrator.confirm_actions(session_id, payload)
    return SessionResponse.model_validate(session.model_dump(mode="json"))
