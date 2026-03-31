from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models.project import Project
from app.domain.models.settings import IntegrationSettings, JiraEmployee, JiraProject
from app.infrastructure.db.models import IntegrationSettingsORM, JiraEmployeeORM, JiraProjectORM


class OrganizationRepository(Protocol):
    def get_settings(self) -> IntegrationSettings: ...

    def update_settings(
        self,
        jira_token: str | None,
        google_calendar_token: str | None,
        jira_base_url: str | None,
    ) -> IntegrationSettings: ...

    def list_employees(self) -> list[JiraEmployee]: ...

    def upsert_employee(self, employee: JiraEmployee) -> JiraEmployee: ...

    def save_employees(self, employees: list[JiraEmployee]) -> list[JiraEmployee]: ...

    def remove_employee(self, account_id: str) -> bool: ...

    def list_jira_projects(self) -> list[JiraProject]: ...

    def upsert_project(self, project: JiraProject) -> JiraProject: ...

    def save_projects(self, projects: list[JiraProject]) -> list[JiraProject]: ...

    def remove_project(self, project_id: str) -> bool: ...

    def list_projects(self) -> list[Project]: ...

    def exists(self, project_id: str) -> bool: ...


class InMemoryOrganizationRepository:
    def __init__(self) -> None:
        self._settings = IntegrationSettings()
        self._employees: list[JiraEmployee] = []
        self._jira_projects: list[JiraProject] = [
            JiraProject(
                project_id="project-alpha",
                project_key="ALPHA",
                name="Project Alpha",
                description="Primary delivery stream for AI MeetingOps",
            ),
            JiraProject(
                project_id="project-beta",
                project_key="BETA",
                name="Project Beta",
                description="Secondary product stream",
            ),
        ]

    def get_settings(self) -> IntegrationSettings:
        return self._settings

    def update_settings(
        self,
        jira_token: str | None,
        google_calendar_token: str | None,
        jira_base_url: str | None,
    ) -> IntegrationSettings:
        self._settings = IntegrationSettings(
            jira_token=jira_token,
            google_calendar_token=google_calendar_token,
            jira_base_url=jira_base_url,
            updated_at=datetime.now(UTC),
        )
        return self._settings

    def list_employees(self) -> list[JiraEmployee]:
        return self._employees

    def upsert_employee(self, employee: JiraEmployee) -> JiraEmployee:
        by_id = {item.account_id: item for item in self._employees}
        by_id[employee.account_id] = employee
        self._employees = sorted(by_id.values(), key=lambda item: item.display_name.lower())
        return by_id[employee.account_id]

    def save_employees(self, employees: list[JiraEmployee]) -> list[JiraEmployee]:
        by_id = {item.account_id: item for item in self._employees}
        for employee in employees:
            by_id[employee.account_id] = employee
        self._employees = sorted(by_id.values(), key=lambda item: item.display_name.lower())
        return self._employees

    def remove_employee(self, account_id: str) -> bool:
        before = len(self._employees)
        self._employees = [employee for employee in self._employees if employee.account_id != account_id]
        return len(self._employees) < before

    def list_jira_projects(self) -> list[JiraProject]:
        return self._jira_projects

    def upsert_project(self, project: JiraProject) -> JiraProject:
        by_id = {item.project_id: item for item in self._jira_projects}
        by_id[project.project_id] = project
        self._jira_projects = sorted(by_id.values(), key=lambda item: item.project_key.lower())
        return by_id[project.project_id]

    def save_projects(self, projects: list[JiraProject]) -> list[JiraProject]:
        by_id = {item.project_id: item for item in self._jira_projects}
        for project in projects:
            by_id[project.project_id] = project
        self._jira_projects = sorted(by_id.values(), key=lambda item: item.project_key.lower())
        return self._jira_projects

    def remove_project(self, project_id: str) -> bool:
        before = len(self._jira_projects)
        self._jira_projects = [project for project in self._jira_projects if project.project_id != project_id]
        return len(self._jira_projects) < before

    def list_projects(self) -> list[Project]:
        return [
            Project(
                project_id=project.project_id,
                name=project.name,
                description=project.description,
            )
            for project in self._jira_projects
        ]

    def exists(self, project_id: str) -> bool:
        return any(project.project_id == project_id for project in self._jira_projects)


class SQLAlchemyOrganizationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_settings(self) -> IntegrationSettings:
        orm = self._get_or_create_settings()
        return IntegrationSettings(
            jira_base_url=orm.jira_base_url,
            jira_token=orm.jira_token,
            google_calendar_token=orm.google_calendar_token,
            updated_at=orm.updated_at,
        )

    def update_settings(
        self,
        jira_token: str | None,
        google_calendar_token: str | None,
        jira_base_url: str | None,
    ) -> IntegrationSettings:
        orm = self._get_or_create_settings()
        orm.jira_token = jira_token
        orm.google_calendar_token = google_calendar_token
        orm.jira_base_url = jira_base_url
        orm.updated_at = datetime.now(UTC)
        self.session.add(orm)
        return self.get_settings()

    def list_employees(self) -> list[JiraEmployee]:
        rows = self.session.scalars(select(JiraEmployeeORM).order_by(JiraEmployeeORM.display_name.asc())).all()
        return [
            JiraEmployee(
                account_id=row.account_id,
                display_name=row.display_name,
                email=row.email,
                active=row.active,
            )
            for row in rows
        ]

    def upsert_employee(self, employee: JiraEmployee) -> JiraEmployee:
        now = datetime.now(UTC)
        row = self.session.get(JiraEmployeeORM, employee.account_id)
        if row is None:
            row = JiraEmployeeORM(
                account_id=employee.account_id,
                display_name=employee.display_name,
                email=str(employee.email) if employee.email else None,
                active=employee.active,
                created_at=now,
                updated_at=now,
            )
            self.session.add(row)
        else:
            row.display_name = employee.display_name
            row.email = str(employee.email) if employee.email else None
            row.active = employee.active
            row.updated_at = now

        return JiraEmployee(
            account_id=row.account_id,
            display_name=row.display_name,
            email=row.email,
            active=row.active,
        )

    def save_employees(self, employees: list[JiraEmployee]) -> list[JiraEmployee]:
        now = datetime.now(UTC)
        existing_rows = self.session.scalars(select(JiraEmployeeORM)).all()
        existing_by_id = {row.account_id: row for row in existing_rows}

        for employee in employees:
            row = existing_by_id.get(employee.account_id)
            if row is None:
                row = JiraEmployeeORM(
                    account_id=employee.account_id,
                    display_name=employee.display_name,
                    email=str(employee.email) if employee.email else None,
                    active=employee.active,
                    created_at=now,
                    updated_at=now,
                )
                self.session.add(row)
            else:
                row.display_name = employee.display_name
                row.email = str(employee.email) if employee.email else None
                row.active = employee.active
                row.updated_at = now

        return self.list_employees()

    def remove_employee(self, account_id: str) -> bool:
        row = self.session.get(JiraEmployeeORM, account_id)
        if row is None:
            return False
        self.session.delete(row)
        return True

    def list_jira_projects(self) -> list[JiraProject]:
        self._ensure_default_projects()
        rows = self.session.scalars(select(JiraProjectORM).order_by(JiraProjectORM.project_key.asc())).all()
        return [
            JiraProject(
                project_id=row.project_id,
                project_key=row.project_key,
                name=row.name,
                description=row.description,
            )
            for row in rows
        ]

    def upsert_project(self, project: JiraProject) -> JiraProject:
        now = datetime.now(UTC)
        row = self.session.get(JiraProjectORM, project.project_id)
        if row is None:
            row = JiraProjectORM(
                project_id=project.project_id,
                project_key=project.project_key,
                name=project.name,
                description=project.description,
                created_at=now,
                updated_at=now,
            )
            self.session.add(row)
        else:
            row.project_key = project.project_key
            row.name = project.name
            row.description = project.description
            row.updated_at = now

        return JiraProject(
            project_id=row.project_id,
            project_key=row.project_key,
            name=row.name,
            description=row.description,
        )

    def save_projects(self, projects: list[JiraProject]) -> list[JiraProject]:
        now = datetime.now(UTC)
        existing_rows = self.session.scalars(select(JiraProjectORM)).all()
        existing_by_id = {row.project_id: row for row in existing_rows}

        for project in projects:
            row = existing_by_id.get(project.project_id)
            if row is None:
                row = JiraProjectORM(
                    project_id=project.project_id,
                    project_key=project.project_key,
                    name=project.name,
                    description=project.description,
                    created_at=now,
                    updated_at=now,
                )
                self.session.add(row)
            else:
                row.project_key = project.project_key
                row.name = project.name
                row.description = project.description
                row.updated_at = now

        return self.list_jira_projects()

    def remove_project(self, project_id: str) -> bool:
        row = self.session.get(JiraProjectORM, project_id)
        if row is None:
            return False
        self.session.delete(row)
        return True

    def list_projects(self) -> list[Project]:
        return [
            Project(
                project_id=project.project_id,
                name=project.name,
                description=project.description,
            )
            for project in self.list_jira_projects()
        ]

    def exists(self, project_id: str) -> bool:
        self._ensure_default_projects()
        return self.session.get(JiraProjectORM, project_id) is not None

    def _get_or_create_settings(self) -> IntegrationSettingsORM:
        orm = self.session.get(IntegrationSettingsORM, 1)
        if orm is None:
            orm = IntegrationSettingsORM(
                id=1,
                jira_base_url=None,
                jira_token=None,
                google_calendar_token=None,
                updated_at=datetime.now(UTC),
            )
            self.session.add(orm)
            self.session.flush()
        return orm

    def _ensure_default_projects(self) -> None:
        existing = self.session.scalar(select(JiraProjectORM.project_id).limit(1))
        if existing is not None:
            return

        now = datetime.now(UTC)
        self.session.add_all(
            [
                JiraProjectORM(
                    project_id="project-alpha",
                    project_key="ALPHA",
                    name="Project Alpha",
                    description="Primary delivery stream for AI MeetingOps",
                    created_at=now,
                    updated_at=now,
                ),
                JiraProjectORM(
                    project_id="project-beta",
                    project_key="BETA",
                    name="Project Beta",
                    description="Secondary product stream",
                    created_at=now,
                    updated_at=now,
                ),
            ]
        )
        self.session.flush()
