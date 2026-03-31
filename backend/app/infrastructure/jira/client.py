from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx


@dataclass
class JiraIssue:
    key: str
    project_id: str
    title: str
    description: str
    assignee: str | None
    due_date: str | None
    priority: str
    issue_type: str
    labels: list[str]
    url: str


@dataclass
class JiraUser:
    account_id: str
    display_name: str
    email: str | None
    active: bool


@dataclass
class JiraProjectRef:
    project_id: str
    project_key: str
    name: str
    description: str


class InMemoryJiraAdapter:
    def __init__(self) -> None:
        self._issues: list[JiraIssue] = []
        self._counter = 1
        self._users: list[JiraUser] = [
            JiraUser(
                account_id="jira-ivan",
                display_name="Ivan Ivanov",
                email="ivan@example.com",
                active=True,
            ),
            JiraUser(
                account_id="jira-anna",
                display_name="Anna Petrova",
                email="anna@example.com",
                active=True,
            ),
            JiraUser(
                account_id="jira-oleg",
                display_name="Oleg Sidorov",
                email="oleg@example.com",
                active=True,
            ),
        ]
        self._projects: list[JiraProjectRef] = [
            JiraProjectRef(
                project_id="project-alpha",
                project_key="ALPHA",
                name="Project Alpha",
                description="Primary delivery stream for AI MeetingOps",
            ),
            JiraProjectRef(
                project_id="project-beta",
                project_key="BETA",
                name="Project Beta",
                description="Secondary product stream",
            ),
        ]

    def search_issues(self, project_id: str, query: str, limit: int = 10) -> list[dict[str, Any]]:
        query_l = query.lower()
        matches = [
            issue
            for issue in self._issues
            if issue.project_id == project_id
            and (query_l in issue.title.lower() or query_l in issue.description.lower())
        ]
        return [issue.__dict__ for issue in matches[:limit]]

    def create_issue(
        self,
        project_id: str,
        title: str,
        description: str,
        assignee: str | None,
        due_date: str | None,
        priority: str,
        issue_type: str,
        labels: list[str],
    ) -> dict[str, Any]:
        issue_key = f"{project_id.upper().replace('-', '')}-{self._counter}"
        self._counter += 1
        issue = JiraIssue(
            key=issue_key,
            project_id=project_id,
            title=title,
            description=description,
            assignee=assignee,
            due_date=due_date,
            priority=priority,
            issue_type=issue_type,
            labels=labels,
            url=f"https://jira.local/browse/{issue_key}",
        )
        self._issues.append(issue)
        return {
            "key": issue.key,
            "url": issue.url,
            "created_at": datetime.now(UTC).isoformat(),
        }

    def list_users(self, jira_token: str, jira_base_url: str | None = None) -> list[dict[str, Any]]:
        if jira_base_url:
            try:
                with httpx.Client(timeout=8.0) as client:
                    response = client.get(
                        f"{jira_base_url.rstrip('/')}/rest/api/3/users/search",
                        params={"query": "", "maxResults": 100},
                        headers={"Authorization": f"Bearer {jira_token}", "Accept": "application/json"},
                    )
                    response.raise_for_status()
                    payload = response.json()
                    return [
                        {
                            "account_id": user.get("accountId", ""),
                            "display_name": user.get("displayName", ""),
                            "email": user.get("emailAddress"),
                            "active": bool(user.get("active", True)),
                        }
                        for user in payload
                        if user.get("accountId")
                    ]
            except Exception:
                # Fallback to local fixtures in environments without external Jira access.
                pass

        return [user.__dict__ for user in self._users]

    def list_projects(self, jira_token: str, jira_base_url: str | None = None) -> list[dict[str, Any]]:
        if jira_base_url:
            try:
                with httpx.Client(timeout=8.0) as client:
                    response = client.get(
                        f"{jira_base_url.rstrip('/')}/rest/api/3/project/search",
                        params={"maxResults": 100},
                        headers={"Authorization": f"Bearer {jira_token}", "Accept": "application/json"},
                    )
                    response.raise_for_status()
                    payload = response.json()
                    values = payload.get("values", [])
                    return [
                        {
                            "project_id": project.get("id", ""),
                            "project_key": project.get("key", ""),
                            "name": project.get("name", ""),
                            "description": project.get("description", ""),
                        }
                        for project in values
                        if project.get("id")
                    ]
            except Exception:
                # Fallback to local fixtures in environments without external Jira access.
                pass

        return [project.__dict__ for project in self._projects]
