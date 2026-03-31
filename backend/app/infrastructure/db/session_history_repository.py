from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.db.models import SessionHistoryORM


class SessionHistoryRepository(Protocol):
    def save_snapshot(self, session_payload: dict[str, Any]) -> None: ...

    def get_snapshot(self, session_id: str) -> dict[str, Any] | None: ...

    def list_recent_by_project(self, project_id: str, limit: int) -> list[dict[str, Any]]: ...

    def list_by_session_ids(self, session_ids: list[str]) -> list[dict[str, Any]]: ...


class InMemorySessionHistoryRepository:
    def __init__(self) -> None:
        self._snapshots: dict[str, dict[str, Any]] = {}

    def save_snapshot(self, session_payload: dict[str, Any]) -> None:
        self._snapshots[str(session_payload["session_id"])] = session_payload

    def get_snapshot(self, session_id: str) -> dict[str, Any] | None:
        return self._snapshots.get(session_id)

    def list_recent_by_project(self, project_id: str, limit: int) -> list[dict[str, Any]]:
        rows = [
            payload
            for payload in self._snapshots.values()
            if payload.get("project_id") == project_id
        ]
        rows.sort(key=lambda item: str(item.get("updated_at", "")), reverse=True)
        return rows[:limit]

    def list_by_session_ids(self, session_ids: list[str]) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for session_id in session_ids:
            payload = self._snapshots.get(session_id)
            if payload:
                result.append(payload)
        return result


class SQLAlchemySessionHistoryRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def save_snapshot(self, session_payload: dict[str, Any]) -> None:
        session_id = str(session_payload["session_id"])
        existing = self.session.scalar(
            select(SessionHistoryORM).where(SessionHistoryORM.session_id == session_id)
        )
        now = datetime.now(UTC)
        if existing is None:
            orm = SessionHistoryORM(
                session_id=session_id,
                project_id=session_payload["project_id"],
                status=session_payload["status"],
                payload=json.dumps(session_payload),
                created_at=now,
                updated_at=now,
            )
            self.session.add(orm)
        else:
            existing.project_id = session_payload["project_id"]
            existing.status = session_payload["status"]
            existing.payload = json.dumps(session_payload)
            existing.updated_at = now

    def get_snapshot(self, session_id: str) -> dict[str, Any] | None:
        row = self.session.get(SessionHistoryORM, session_id)
        if row is None:
            return None
        return json.loads(row.payload)

    def list_recent_by_project(self, project_id: str, limit: int) -> list[dict[str, Any]]:
        rows = self.session.scalars(
            select(SessionHistoryORM)
            .where(SessionHistoryORM.project_id == project_id)
            .order_by(SessionHistoryORM.updated_at.desc())
            .limit(limit)
        ).all()
        return [json.loads(row.payload) for row in rows]

    def list_by_session_ids(self, session_ids: list[str]) -> list[dict[str, Any]]:
        if not session_ids:
            return []
        rows = self.session.scalars(
            select(SessionHistoryORM).where(SessionHistoryORM.session_id.in_(session_ids))
        ).all()
        payloads = [json.loads(row.payload) for row in rows]
        payloads.sort(
            key=lambda item: session_ids.index(str(item.get("session_id"))),
        )
        return payloads
