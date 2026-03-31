from __future__ import annotations

from app.infrastructure.llm.mcp_client import MCPClient


class Retriever:
    def __init__(self, mcp_client: MCPClient, default_top_k: int = 5) -> None:
        self.mcp_client = mcp_client
        self.default_top_k = default_top_k

    async def retrieve(self, query: str, project_id: str, top_k: int | None = None) -> list[dict]:
        payload = {
            "query": query,
            "project_id": project_id,
            "top_k": top_k or self.default_top_k,
        }
        response = await self.mcp_client.call_tool("kb.search", payload)
        return response["chunks"]
