from __future__ import annotations

from typing import Any
from datetime import UTC, datetime
from uuid import UUID

from app.core.errors import NotFoundError
from app.domain.models.session import SessionCreatePayload, SessionState
from app.infrastructure.db.uow import UnitOfWorkFactory
from app.infrastructure.repositories.session_repository import SessionRepository


class SessionService:
    def __init__(
        self,
        session_repository: SessionRepository,
        uow_factory: UnitOfWorkFactory,
    ) -> None:
        self.session_repository = session_repository
        self.uow_factory = uow_factory

    def create_session(self, payload: SessionCreatePayload) -> SessionState:
        session = SessionState(**payload.model_dump())
        self.save_session(session)
        self.add_log(
            session.session_id,
            "info",
            "Session created",
            {"status": session.status.value, "project_id": session.project_id},
        )
        return session

    def get_session(self, session_id: UUID) -> SessionState:
        session = self.session_repository.get(session_id)
        if session is None:
            raise NotFoundError("Session not found", {"session_id": str(session_id)})

        with self.uow_factory() as uow:
            session.logs = uow.audit_repository.list_for_session(session_id)
        return session

    def save_session(self, session: SessionState) -> SessionState:
        session.updated_at = datetime.now(UTC)
        saved = self.session_repository.save(session)
        with self.uow_factory() as uow:
            uow.session_history_repository.save_snapshot(saved.model_dump(mode="json"))
            uow.commit()
        return saved

    def add_log(self, session_id: UUID, level: str, message: str, payload: dict | None = None) -> None:
        with self.uow_factory() as uow:
            uow.audit_repository.log(session_id, level, message, payload or {})
            uow.commit()

    def get_project_history_context(
        self,
        *,
        project_id: str,
        current_session_id: UUID,
        limit: int = 5,
        session_ids: list[UUID] | None = None,
    ) -> list[dict[str, Any]]:
        with self.uow_factory() as uow:
            history_repository = uow.session_history_repository
            if session_ids:
                snapshots = history_repository.list_by_session_ids([str(value) for value in session_ids])
            else:
                snapshots = history_repository.list_recent_by_project(project_id, limit=max(1, limit))

        context: list[dict[str, Any]] = []
        for payload in snapshots:
            session_id = str(payload.get("session_id", ""))
            if not session_id or session_id == str(current_session_id):
                continue
            analysis = payload.get("analysis_result") or {}
            decisions = analysis.get("decisions") or []
            action_items = analysis.get("action_items") or []
            context.append(
                {
                    "session_id": session_id,
                    "meeting_title": payload.get("meeting_title"),
                    "meeting_date": payload.get("meeting_date"),
                    "status": payload.get("status"),
                    "updated_at": payload.get("updated_at"),
                    "summary": analysis.get("meeting_summary"),
                    "decisions": decisions[:5],
                    "action_items_count": len(action_items),
                }
            )
        return context
