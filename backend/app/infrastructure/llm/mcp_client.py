from __future__ import annotations

import json
from typing import Any

import httpx


class MCPClient:
    def __init__(self, base_url: str, timeout_seconds: float = 15.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    async def call_tool(self, tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            from fastmcp import Client  # type: ignore
        except Exception:
            return await self._call_via_http_compat(tool_name, payload)

        try:
            async with Client(self.base_url) as client:
                result = await client.call_tool(tool_name, payload)
            normalized = self._normalize_result(result)
            if not isinstance(normalized, dict):
                raise ValueError("MCP tool result is not a JSON object")
            return normalized
        except Exception:
            # Compatibility fallback for local tests or older server variants.
            return await self._call_via_http_compat(tool_name, payload)

    async def _call_via_http_compat(self, tool_name: str, payload: dict[str, Any]) -> dict[str, Any]:
        compat_base = self.base_url
        if compat_base.endswith("/mcp"):
            compat_base = compat_base[: -len("/mcp")]
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(f"{compat_base}/mcp/tools/{tool_name}/invoke", json=payload)
            response.raise_for_status()
            return response.json()

    def _normalize_result(self, result: Any) -> Any:
        if isinstance(result, dict):
            return result

        if hasattr(result, "data"):
            data = getattr(result, "data")
            if isinstance(data, dict):
                return data

        if hasattr(result, "content"):
            content = getattr(result, "content")
            if isinstance(content, list) and content:
                first = content[0]
                if hasattr(first, "text"):
                    text = getattr(first, "text")
                    try:
                        return json.loads(text)
                    except Exception:
                        return {"result": text}

        if hasattr(result, "model_dump"):
            payload = result.model_dump()
            if isinstance(payload, dict):
                return payload

        return result
