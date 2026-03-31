from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.core.errors import ValidationError
from app.infrastructure.calendar.client import InMemoryCalendarAdapter
from app.infrastructure.jira.client import InMemoryJiraAdapter
from app.infrastructure.vectorstore.store import VectorStore
from app.mcp.tools.schemas import (
    AuditLogInput,
    AuditLogOutput,
    CalendarCreateEventInput,
    CalendarCreateEventOutput,
    CalendarFindSlotsInput,
    CalendarFindSlotsOutput,
    JiraCreateInput,
    JiraCreateOutput,
    JiraListProjectsInput,
    JiraListProjectsOutput,
    JiraListUsersInput,
    JiraListUsersOutput,
    JiraSearchInput,
    JiraSearchOutput,
    KBSearchInput,
    KBSearchOutput,
    SessionGetInput,
    SessionGetOutput,
    SessionSaveInput,
    SessionSaveOutput,
)


class SessionToolStore:
    def __init__(self) -> None:
        self._sessions: dict[UUID, dict[str, Any]] = {}

    def get(self, session_id: UUID) -> dict[str, Any] | None:
        return self._sessions.get(session_id)

    def save(self, session_id: UUID, payload: dict[str, Any]) -> None:
        self._sessions[session_id] = payload


class AuditToolStore:
    def __init__(self) -> None:
        self._records: list[dict[str, Any]] = []

    def append(self, record: dict[str, Any]) -> None:
        self._records.append(record)


class MCPToolHandlers:
    def __init__(
        self,
        vector_store: VectorStore,
        jira_adapter: InMemoryJiraAdapter,
        calendar_adapter: InMemoryCalendarAdapter,
        session_store: SessionToolStore,
        audit_store: AuditToolStore,
    ) -> None:
        self.vector_store = vector_store
        self.jira_adapter = jira_adapter
        self.calendar_adapter = calendar_adapter
        self.session_store = session_store
        self.audit_store = audit_store

    def _validate_project_scope(self, project_id: str) -> None:
        if not project_id.strip():
            raise ValidationError(
                "Project id is required",
                {"field": "project_id", "value": project_id},
            )

    def kb_search(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = KBSearchInput.model_validate(payload)
        self._validate_project_scope(request.project_id)
        chunks = self.vector_store.search(request.query, request.project_id, request.top_k)
        return KBSearchOutput(chunks=[chunk.model_dump(mode="json") for chunk in chunks]).model_dump()

    def jira_search_issues(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = JiraSearchInput.model_validate(payload)
        self._validate_project_scope(request.project_id)
        issues = self.jira_adapter.search_issues(request.project_id, request.query, request.limit)
        return JiraSearchOutput(issues=issues).model_dump()

    def jira_list_users(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = JiraListUsersInput.model_validate(payload)
        users = self.jira_adapter.list_users(request.jira_token, request.jira_base_url)
        return JiraListUsersOutput(users=users).model_dump()

    def jira_list_projects(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = JiraListProjectsInput.model_validate(payload)
        projects = self.jira_adapter.list_projects(request.jira_token, request.jira_base_url)
        return JiraListProjectsOutput(projects=projects).model_dump()

    def jira_create_issue(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = JiraCreateInput.model_validate(payload)
        self._validate_project_scope(request.project_id)
        result = self.jira_adapter.create_issue(
            project_id=request.project_id,
            title=request.title,
            description=request.description,
            assignee=request.assignee,
            due_date=request.due_date,
            priority=request.priority.value,
            issue_type=request.issue_type.value,
            labels=request.labels,
        )
        return JiraCreateOutput(**result).model_dump()

    def calendar_find_slots(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = CalendarFindSlotsInput.model_validate(payload)
        if request.date_from >= request.date_to:
            raise ValidationError("date_from must be less than date_to", {"field": "date_from/date_to"})
        slots = self.calendar_adapter.find_slots(
            participants=request.participants,
            duration_minutes=request.duration_minutes,
            date_from=request.date_from,
            date_to=request.date_to,
        )
        return CalendarFindSlotsOutput(slots=slots).model_dump()

    def calendar_create_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = CalendarCreateEventInput.model_validate(payload)
        if request.start_at >= request.end_at:
            raise ValidationError("start_at must be less than end_at")

        normalized_start = request.start_at
        if normalized_start.tzinfo is None:
            normalized_start = normalized_start.replace(tzinfo=UTC)
        if normalized_start < datetime.now(UTC):
            raise ValidationError("start_at cannot be in the past")

        result = self.calendar_adapter.create_event(
            title=request.title,
            description=request.description,
            participants=request.participants,
            start_at=request.start_at,
            end_at=request.end_at,
            location=request.location,
        )
        return CalendarCreateEventOutput(**result).model_dump()

    def session_get(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = SessionGetInput.model_validate(payload)
        session = self.session_store.get(request.session_id)
        return SessionGetOutput(session=session).model_dump()

    def session_save(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = SessionSaveInput.model_validate(payload)
        self.session_store.save(request.session_id, request.state_payload)
        return SessionSaveOutput(saved=True).model_dump()

    def audit_log(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = AuditLogInput.model_validate(payload)
        self.audit_store.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "level": request.level,
                "message": request.message,
                "payload": request.payload,
            }
        )
        return AuditLogOutput(logged=True).model_dump()
