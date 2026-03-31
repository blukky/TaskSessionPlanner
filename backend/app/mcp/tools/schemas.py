from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums.issue_type import IssueType
from app.domain.enums.priority import Priority


class MCPModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ToolEnvelope(MCPModel):
    tool_name: str
    payload: dict[str, Any]


class KBSearchInput(MCPModel):
    query: str = Field(min_length=1)
    project_id: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class KBSearchOutput(MCPModel):
    chunks: list[dict[str, Any]]


class JiraSearchInput(MCPModel):
    project_id: str = Field(min_length=1)
    query: str = Field(min_length=1)
    limit: int = Field(default=10, ge=1, le=100)


class JiraSearchOutput(MCPModel):
    issues: list[dict[str, Any]]


class JiraListUsersInput(MCPModel):
    jira_token: str = Field(min_length=1)
    jira_base_url: str | None = None


class JiraListUsersOutput(MCPModel):
    users: list[dict[str, Any]]


class JiraListProjectsInput(MCPModel):
    jira_token: str = Field(min_length=1)
    jira_base_url: str | None = None


class JiraListProjectsOutput(MCPModel):
    projects: list[dict[str, Any]]


class JiraCreateInput(MCPModel):
    project_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    assignee: str | None = None
    due_date: str | None = None
    priority: Priority
    issue_type: IssueType
    labels: list[str] = Field(default_factory=list)


class JiraCreateOutput(MCPModel):
    key: str
    url: str
    created_at: str


class CalendarFindSlotsInput(MCPModel):
    participants: list[str] = Field(min_length=1)
    duration_minutes: int = Field(ge=15, le=180)
    date_from: datetime
    date_to: datetime


class CalendarFindSlotsOutput(MCPModel):
    slots: list[dict[str, Any]]


class CalendarCreateEventInput(MCPModel):
    title: str = Field(min_length=1)
    description: str = ""
    participants: list[str] = Field(min_length=1)
    start_at: datetime
    end_at: datetime
    location: str | None = None


class CalendarCreateEventOutput(MCPModel):
    event_id: str
    start_at: str
    end_at: str


class SessionGetInput(MCPModel):
    session_id: UUID


class SessionSaveInput(MCPModel):
    session_id: UUID
    state_payload: dict[str, Any]


class SessionGetOutput(MCPModel):
    session: dict[str, Any] | None = None


class SessionSaveOutput(MCPModel):
    saved: bool


class AuditLogInput(MCPModel):
    session_id: UUID
    level: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)


class AuditLogOutput(MCPModel):
    logged: bool
