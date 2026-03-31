from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.db.models import AuditLogORM


class AuditRepository(Protocol):
    def log(self, session_id: UUID, level: str, message: str, payload: dict[str, Any]) -> dict[str, Any]: ...

    def list_for_session(self, session_id: UUID) -> list[dict[str, Any]]: ...


class InMemoryAuditRepository:
    def __init__(self) -> None:
        self._logs: dict[UUID, list[dict[str, Any]]] = {}

    def log(self, session_id: UUID, level: str, message: str, payload: dict[str, Any]) -> dict[str, Any]:
        record = {
            "timestamp": datetime.now(UTC).isoformat(),
            "session_id": str(session_id),
            "level": level,
            "message": message,
            "payload": payload,
        }
        self._logs.setdefault(session_id, []).append(record)
        return record

    def list_for_session(self, session_id: UUID) -> list[dict[str, Any]]:
        return self._logs.get(session_id, [])


class SQLAlchemyAuditRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def log(self, session_id: UUID, level: str, message: str, payload: dict[str, Any]) -> dict[str, Any]:
        timestamp = datetime.now(UTC)
        record = AuditLogORM(
            session_id=str(session_id),
            level=level,
            message=message,
            payload=json.dumps(payload, default=str),
            timestamp=timestamp,
        )
        self.session.add(record)
        return {
            "timestamp": timestamp.isoformat(),
            "session_id": str(session_id),
            "level": level,
            "message": message,
            "payload": payload,
        }

    def list_for_session(self, session_id: UUID) -> list[dict[str, Any]]:
        rows = self.session.scalars(
            select(AuditLogORM)
            .where(AuditLogORM.session_id == str(session_id))
            .order_by(AuditLogORM.timestamp.asc(), AuditLogORM.id.asc())
        ).all()
        return [
            {
                "timestamp": row.timestamp.isoformat(),
                "session_id": row.session_id,
                "level": row.level,
                "message": row.message,
                "payload": json.loads(row.payload),
            }
            for row in rows
        ]
