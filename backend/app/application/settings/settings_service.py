from __future__ import annotations

from app.core.errors import ValidationError
from app.domain.models.settings import IntegrationSettings, JiraEmployee, JiraProject
from app.infrastructure.db.uow import UnitOfWorkFactory
from app.infrastructure.jira.client import InMemoryJiraAdapter


class SettingsService:
    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        jira_adapter: InMemoryJiraAdapter,
    ) -> None:
        self.uow_factory = uow_factory
        self.jira_adapter = jira_adapter

    def get_settings(self) -> IntegrationSettings:
        with self.uow_factory() as uow:
            return uow.organization_repository.get_settings()

    def update_tokens(
        self,
        jira_token: str | None,
        google_calendar_token: str | None,
        jira_base_url: str | None,
    ) -> IntegrationSettings:
        with self.uow_factory() as uow:
            current = uow.organization_repository.get_settings()
            if jira_base_url and not jira_base_url.startswith(("http://", "https://")):
                raise ValidationError(
                    "jira_base_url must start with http:// or https://",
                    {"field": "jira_base_url"},
                )

            updated = uow.organization_repository.update_settings(
                jira_token=jira_token if jira_token is not None else current.jira_token,
                google_calendar_token=(
                    google_calendar_token
                    if google_calendar_token is not None
                    else current.google_calendar_token
                ),
                jira_base_url=jira_base_url if jira_base_url is not None else current.jira_base_url,
            )
            uow.commit()
            return updated

    def list_employees(self) -> list[JiraEmployee]:
        with self.uow_factory() as uow:
            return uow.organization_repository.list_employees()

    def list_projects(self) -> list[JiraProject]:
        with self.uow_factory() as uow:
            return uow.organization_repository.list_jira_projects()

    def add_employee(
        self,
        account_id: str,
        display_name: str,
        email: str | None,
        active: bool = True,
    ) -> JiraEmployee:
        normalized_account_id = account_id.strip()
        normalized_display_name = display_name.strip()
        if not normalized_account_id:
            raise ValidationError("account_id is required", {"field": "account_id"})
        if not normalized_display_name:
            raise ValidationError("display_name is required", {"field": "display_name"})

        employee = JiraEmployee(
            account_id=normalized_account_id,
            display_name=normalized_display_name,
            email=email,
            active=active,
        )
        with self.uow_factory() as uow:
            saved = uow.organization_repository.upsert_employee(employee)
            uow.commit()
            return saved

    def add_project(
        self,
        project_id: str,
        project_key: str,
        name: str,
        description: str | None = None,
    ) -> JiraProject:
        normalized_project_id = project_id.strip()
        normalized_project_key = project_key.strip()
        normalized_name = name.strip()
        if not normalized_project_id:
            raise ValidationError("project_id is required", {"field": "project_id"})
        if not normalized_project_key:
            raise ValidationError("project_key is required", {"field": "project_key"})
        if not normalized_name:
            raise ValidationError("name is required", {"field": "name"})

        project = JiraProject(
            project_id=normalized_project_id,
            project_key=normalized_project_key,
            name=normalized_name,
            description=(description or "").strip(),
        )
        with self.uow_factory() as uow:
            saved = uow.organization_repository.upsert_project(project)
            uow.commit()
            return saved

    def remove_employee(self, account_id: str) -> bool:
        with self.uow_factory() as uow:
            deleted = uow.organization_repository.remove_employee(account_id)
            if deleted:
                uow.commit()
            return deleted

    def remove_project(self, project_id: str) -> bool:
        with self.uow_factory() as uow:
            deleted = uow.organization_repository.remove_project(project_id)
            if deleted:
                uow.commit()
            return deleted

    def sync_from_jira(self) -> dict[str, int]:
        with self.uow_factory() as uow:
            settings = uow.organization_repository.get_settings()

        if not settings.jira_token:
            raise ValidationError("Jira token is required to sync data", {"field": "jira_token"})

        users_payload = self.jira_adapter.list_users(
            jira_token=settings.jira_token,
            jira_base_url=settings.jira_base_url,
        )
        projects_payload = self.jira_adapter.list_projects(
            jira_token=settings.jira_token,
            jira_base_url=settings.jira_base_url,
        )

        employees = [JiraEmployee.model_validate(item) for item in users_payload]
        projects = [JiraProject.model_validate(item) for item in projects_payload]

        with self.uow_factory() as uow:
            uow.organization_repository.save_employees(employees)
            uow.organization_repository.save_projects(projects)
            uow.commit()

        return {
            "employees_synced": len(employees),
            "projects_synced": len(projects),
        }
