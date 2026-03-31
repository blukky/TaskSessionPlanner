from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class IntegrationSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jira_base_url: str | None = None
    jira_token: str | None = None
    google_calendar_token: str | None = None
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class JiraEmployee(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: str
    display_name: str
    email: EmailStr | None = None
    active: bool = True


class JiraProject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str
    project_key: str
    name: str
    description: str = ""
