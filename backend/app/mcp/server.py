from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Callable

from app.core.errors import AppError
from app.infrastructure.calendar.client import InMemoryCalendarAdapter
from app.infrastructure.jira.client import InMemoryJiraAdapter
from app.infrastructure.vectorstore.qdrant_store import QdrantVectorStore
from app.infrastructure.vectorstore.store import InMemoryVectorStore
from app.mcp.tools.handlers import AuditToolStore, MCPToolHandlers, SessionToolStore


def _build_vector_store():
    provider = os.getenv("VECTOR_STORE_PROVIDER", "inmemory").lower()
    if provider == "qdrant":
        return QdrantVectorStore(
            base_url=os.getenv("QDRANT_URL", "http://qdrant:6333"),
            collection=os.getenv("QDRANT_COLLECTION", "meetingops_chunks"),
        )

    data_path = Path(__file__).resolve().parent.parent / "infrastructure" / "vectorstore" / "data" / "sample_kb.json"
    return InMemoryVectorStore.from_json(data_path)


def _build_handlers() -> MCPToolHandlers:
    return MCPToolHandlers(
        vector_store=_build_vector_store(),
        jira_adapter=InMemoryJiraAdapter(),
        calendar_adapter=InMemoryCalendarAdapter(),
        session_store=SessionToolStore(),
        audit_store=AuditToolStore(),
    )


def _build_tool_map(handlers: MCPToolHandlers) -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "kb.search": handlers.kb_search,
        "jira.search_issues": handlers.jira_search_issues,
        "jira.create_issue": handlers.jira_create_issue,
        "jira.list_users": handlers.jira_list_users,
        "jira.list_projects": handlers.jira_list_projects,
        "calendar.find_slots": handlers.calendar_find_slots,
        "calendar.create_event": handlers.calendar_create_event,
        "session.get": handlers.session_get,
        "session.save": handlers.session_save,
        "audit.log": handlers.audit_log,
    }


def create_tool_invoker() -> Callable[[str, dict[str, Any]], dict[str, Any]]:
    tool_map = _build_tool_map(_build_handlers())

    def _invoke(tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        handler = tool_map.get(tool_name)
        if handler is None:
            raise AppError(error_code="TOOL_NOT_ALLOWED", message="Tool is not allowed", status_code=403)
        return handler(payload)

    return _invoke


_GLOBAL_INVOKE = create_tool_invoker()


def invoke_tool(tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
    return _GLOBAL_INVOKE(tool_name, payload)


def create_fastmcp_server():
    from fastmcp import FastMCP  # type: ignore

    mcp = FastMCP("AI MeetingOps MCP")
    invoke = create_tool_invoker()

    @mcp.tool(name="kb.search")
    def kb_search(query: str, project_id: str, top_k: int = 5) -> dict[str, Any]:
        return invoke("kb.search", {"query": query, "project_id": project_id, "top_k": top_k})

    @mcp.tool(name="jira.search_issues")
    def jira_search_issues(project_id: str, query: str, limit: int = 10) -> dict[str, Any]:
        return invoke(
            "jira.search_issues",
            {"project_id": project_id, "query": query, "limit": limit},
        )

    @mcp.tool(name="jira.create_issue")
    def jira_create_issue(
        project_id: str,
        title: str,
        description: str,
        assignee: str | None,
        due_date: str | None,
        priority: str,
        issue_type: str,
        labels: list[str] | None = None,
    ) -> dict[str, Any]:
        return invoke(
            "jira.create_issue",
            {
                "project_id": project_id,
                "title": title,
                "description": description,
                "assignee": assignee,
                "due_date": due_date,
                "priority": priority,
                "issue_type": issue_type,
                "labels": labels or [],
            },
        )

    @mcp.tool(name="jira.list_users")
    def jira_list_users(jira_token: str, jira_base_url: str | None = None) -> dict[str, Any]:
        return invoke(
            "jira.list_users",
            {"jira_token": jira_token, "jira_base_url": jira_base_url},
        )

    @mcp.tool(name="jira.list_projects")
    def jira_list_projects(jira_token: str, jira_base_url: str | None = None) -> dict[str, Any]:
        return invoke(
            "jira.list_projects",
            {"jira_token": jira_token, "jira_base_url": jira_base_url},
        )

    @mcp.tool(name="calendar.find_slots")
    def calendar_find_slots(
        participants: list[str],
        duration_minutes: int,
        date_from: str,
        date_to: str,
    ) -> dict[str, Any]:
        return invoke(
            "calendar.find_slots",
            {
                "participants": participants,
                "duration_minutes": duration_minutes,
                "date_from": date_from,
                "date_to": date_to,
            },
        )

    @mcp.tool(name="calendar.create_event")
    def calendar_create_event(
        title: str,
        description: str,
        participants: list[str],
        start_at: str,
        end_at: str,
        location: str | None = None,
    ) -> dict[str, Any]:
        return invoke(
            "calendar.create_event",
            {
                "title": title,
                "description": description,
                "participants": participants,
                "start_at": start_at,
                "end_at": end_at,
                "location": location,
            },
        )

    @mcp.tool(name="session.get")
    def session_get(session_id: str) -> dict[str, Any]:
        return invoke("session.get", {"session_id": session_id})

    @mcp.tool(name="session.save")
    def session_save(session_id: str, state_payload: dict[str, Any]) -> dict[str, Any]:
        return invoke("session.save", {"session_id": session_id, "state_payload": state_payload})

    @mcp.tool(name="audit.log")
    def audit_log(
        session_id: str,
        level: str,
        message: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return invoke(
            "audit.log",
            {
                "session_id": session_id,
                "level": level,
                "message": message,
                "payload": payload or {},
            },
        )

    return mcp


def create_mcp_app():
    mcp = create_fastmcp_server()

    # Handle API differences across FastMCP versions.
    for attr in ("http_app", "asgi_app", "app"):
        candidate = getattr(mcp, attr, None)
        if candidate is None:
            continue
        if callable(candidate):
            try:
                return candidate(path="/mcp")
            except TypeError:
                try:
                    return candidate()
                except TypeError:
                    continue
        return candidate

    raise RuntimeError("Failed to create ASGI app from FastMCP server")


app = create_mcp_app()
