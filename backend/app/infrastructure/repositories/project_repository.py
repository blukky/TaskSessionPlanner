from __future__ import annotations

from typing import Protocol

from app.domain.models.project import Project


class ProjectRepository(Protocol):
    def list_projects(self) -> list[Project]: ...

    def exists(self, project_id: str) -> bool: ...


class InMemoryProjectRepository:
    def __init__(self, projects: list[Project] | None = None) -> None:
        self._projects = projects or [
            Project(
                project_id="project-alpha",
                name="Project Alpha",
                description="Primary delivery stream for AI MeetingOps",
            ),
            Project(
                project_id="project-beta",
                name="Project Beta",
                description="Secondary product stream",
            ),
        ]

    def list_projects(self) -> list[Project]:
        return self._projects

    def exists(self, project_id: str) -> bool:
        project_ids = {project.project_id for project in self._projects}
        return project_id in project_ids
