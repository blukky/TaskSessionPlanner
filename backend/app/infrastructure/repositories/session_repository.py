from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from redis import Redis

from app.domain.models.session import SessionState


class SessionRepository(Protocol):
    def save(self, session: SessionState) -> SessionState: ...

    def get(self, session_id: UUID) -> SessionState | None: ...


class InMemorySessionRepository:
    def __init__(self) -> None:
        self._store: dict[UUID, SessionState] = {}

    def save(self, session: SessionState) -> SessionState:
        session.updated_at = datetime.now(UTC)
        self._store[session.session_id] = session
        return session

    def get(self, session_id: UUID) -> SessionState | None:
        return self._store.get(session_id)


class RedisSessionRepository:
    def __init__(self, redis_client: Redis, ttl_seconds: int = 60 * 60 * 24 * 3) -> None:
        self.redis = redis_client
        self.ttl_seconds = ttl_seconds

    @staticmethod
    def _key(session_id: UUID) -> str:
        return f"meetingops:session:{session_id}"

    def save(self, session: SessionState) -> SessionState:
        session.updated_at = datetime.now(UTC)
        self.redis.setex(
            self._key(session.session_id),
            self.ttl_seconds,
            json.dumps(session.model_dump(mode="json")),
        )
        return session

    def get(self, session_id: UUID) -> SessionState | None:
        raw = self.redis.get(self._key(session_id))
        if not raw:
            return None
        payload = json.loads(raw)
        return SessionState.model_validate(payload)
