from __future__ import annotations

from typing import Any

import httpx

from app.application.rag.embeddings import pseudo_embedding
from app.domain.models.session import RetrievedChunk


class QdrantVectorStore:
    def __init__(self, base_url: str, collection: str, timeout_seconds: float = 3.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.collection = collection
        self.timeout_seconds = timeout_seconds

    def search(self, query: str, project_id: str, top_k: int) -> list[RetrievedChunk]:
        vector = pseudo_embedding(query, dimensions=16)
        request_payload: dict[str, Any] = {
            "vector": vector,
            "limit": max(top_k * 3, top_k),
            "with_payload": True,
        }

        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.base_url}/collections/{self.collection}/points/search",
                json=request_payload,
            )
            response.raise_for_status()
            payload = response.json()

        points = payload.get("result", [])
        chunks: list[RetrievedChunk] = []
        for point in points:
            raw_payload = point.get("payload", {})
            if raw_payload.get("project_id") != project_id:
                continue
            chunks.append(
                RetrievedChunk(
                    chunk_id=str(raw_payload.get("chunk_id", point.get("id", "unknown"))),
                    source=str(raw_payload.get("source", "qdrant")),
                    project_id=str(raw_payload.get("project_id", project_id)),
                    score=float(point.get("score", 0.0)),
                    text=str(raw_payload.get("text", "")),
                )
            )
            if len(chunks) >= top_k:
                break

        return chunks
