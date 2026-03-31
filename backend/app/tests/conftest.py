from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import Container, get_container
from app.core.config import Settings
from app.main import create_app
from app.mcp.server import create_tool_invoker


class LocalMCPClient:
    def __init__(self) -> None:
        self._invoke = create_tool_invoker()

    async def call_tool(self, tool_name: str, payload: dict) -> dict:
        return self._invoke(tool_name, payload)


@pytest.fixture
def test_client() -> TestClient:
    settings = Settings(
        APP_ENV="test",
        USE_IN_MEMORY_STORES=True,
        SESSION_TRANSCRIPT_MIN_LENGTH=100,
        GLOBAL_CONFIDENCE_THRESHOLD=0.85,
    )
    container = Container(settings)
    mcp_client = LocalMCPClient()
    container.mcp_client = mcp_client
    container.retriever.mcp_client = mcp_client
    container.orchestrator.mcp_client = mcp_client

    app = create_app()
    app.dependency_overrides[get_container] = lambda: container

    with TestClient(app) as client:
        yield client
