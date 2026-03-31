from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import Container, get_container
from app.api.schemas.settings import (
    EmployeeResponse,
    IntegrationSettingsResponse,
    JiraProjectResponse,
    JiraSyncResponse,
    UpsertEmployeeRequest,
    UpsertProjectRequest,
    UpdateTokensRequest,
)
from app.core.errors import NotFoundError

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=IntegrationSettingsResponse)
def get_settings(container: Container = Depends(get_container)) -> IntegrationSettingsResponse:
    settings = container.settings_service.get_settings()
    runtime = container.settings
    return IntegrationSettingsResponse(
        jira_base_url=settings.jira_base_url,
        jira_token_configured=bool(settings.jira_token),
        google_calendar_token_configured=bool(settings.google_calendar_token),
        llm_enabled=runtime.llm_enabled,
        llm_provider=runtime.llm_provider,
        llm_model=runtime.llm_model,
        llm_base_url=runtime.llm_effective_base_url,
        llm_api_key_configured=bool(runtime.llm_effective_api_key),
        llm_temperature=runtime.llm_temperature,
        llm_max_tokens=runtime.llm_max_tokens,
        llm_timeout_seconds=runtime.llm_timeout_seconds,
        llm_max_retries=runtime.llm_max_retries,
        llm_fallback_to_rule_based=runtime.llm_fallback_to_rule_based,
        updated_at=settings.updated_at,
    )


@router.put("/tokens", response_model=IntegrationSettingsResponse)
def update_tokens(
    payload: UpdateTokensRequest,
    container: Container = Depends(get_container),
) -> IntegrationSettingsResponse:
    settings = container.settings_service.update_tokens(
        jira_token=payload.jira_token,
        google_calendar_token=payload.google_calendar_token,
        jira_base_url=payload.jira_base_url,
    )
    runtime = container.settings
    return IntegrationSettingsResponse(
        jira_base_url=settings.jira_base_url,
        jira_token_configured=bool(settings.jira_token),
        google_calendar_token_configured=bool(settings.google_calendar_token),
        llm_enabled=runtime.llm_enabled,
        llm_provider=runtime.llm_provider,
        llm_model=runtime.llm_model,
        llm_base_url=runtime.llm_effective_base_url,
        llm_api_key_configured=bool(runtime.llm_effective_api_key),
        llm_temperature=runtime.llm_temperature,
        llm_max_tokens=runtime.llm_max_tokens,
        llm_timeout_seconds=runtime.llm_timeout_seconds,
        llm_max_retries=runtime.llm_max_retries,
        llm_fallback_to_rule_based=runtime.llm_fallback_to_rule_based,
        updated_at=settings.updated_at,
    )


@router.post("/sync/jira", response_model=JiraSyncResponse)
def sync_from_jira(container: Container = Depends(get_container)) -> JiraSyncResponse:
    synced = container.settings_service.sync_from_jira()
    return JiraSyncResponse(**synced)


@router.get("/employees", response_model=list[EmployeeResponse])
def list_employees(container: Container = Depends(get_container)) -> list[EmployeeResponse]:
    return [EmployeeResponse.model_validate(item.model_dump()) for item in container.settings_service.list_employees()]


@router.post("/employees", response_model=EmployeeResponse)
def add_employee(
    payload: UpsertEmployeeRequest,
    container: Container = Depends(get_container),
) -> EmployeeResponse:
    employee = container.settings_service.add_employee(
        account_id=payload.account_id,
        display_name=payload.display_name,
        email=payload.email,
        active=payload.active,
    )
    return EmployeeResponse.model_validate(employee.model_dump())


@router.delete("/employees/{account_id}")
def delete_employee(account_id: str, container: Container = Depends(get_container)) -> dict[str, bool]:
    deleted = container.settings_service.remove_employee(account_id)
    if not deleted:
        raise NotFoundError("Employee not found", {"account_id": account_id})
    return {"deleted": True}


@router.get("/projects", response_model=list[JiraProjectResponse])
def list_projects(container: Container = Depends(get_container)) -> list[JiraProjectResponse]:
    return [JiraProjectResponse.model_validate(item.model_dump()) for item in container.settings_service.list_projects()]


@router.post("/projects", response_model=JiraProjectResponse)
def add_project(
    payload: UpsertProjectRequest,
    container: Container = Depends(get_container),
) -> JiraProjectResponse:
    project = container.settings_service.add_project(
        project_id=payload.project_id,
        project_key=payload.project_key,
        name=payload.name,
        description=payload.description,
    )
    return JiraProjectResponse.model_validate(project.model_dump())


@router.delete("/projects/{project_id}")
def delete_project(project_id: str, container: Container = Depends(get_container)) -> dict[str, bool]:
    deleted = container.settings_service.remove_project(project_id)
    if not deleted:
        raise NotFoundError("Project not found", {"project_id": project_id})
    return {"deleted": True}
