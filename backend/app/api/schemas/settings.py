from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class IntegrationSettingsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jira_base_url: str | None
    jira_token_configured: bool
    google_calendar_token_configured: bool
    updated_at: datetime


class UpdateTokensRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    jira_base_url: str | None = None
    jira_token: str | None = None
    google_calendar_token: str | None = None


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: str
    display_name: str
    email: str | None
    active: bool


class UpsertEmployeeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    email: EmailStr | None = None
    active: bool = True


class JiraProjectResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str
    project_key: str
    name: str
    description: str


class UpsertProjectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1)
    project_key: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str = ""


class JiraSyncResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    employees_synced: int
    projects_synced: int
