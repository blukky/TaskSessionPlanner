from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

from app.domain.models.session import RetrievedChunk


class VectorStore(Protocol):
    def search(self, query: str, project_id: str, top_k: int) -> list[RetrievedChunk]: ...


class InMemoryVectorStore:
    def __init__(self, chunks: list[dict]) -> None:
        self._chunks = chunks

    @classmethod
    def from_json(cls, path: str | Path) -> "InMemoryVectorStore":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(payload)

    def search(self, query: str, project_id: str, top_k: int) -> list[RetrievedChunk]:
        query_tokens = {token.lower() for token in query.split() if token.strip()}
        scoped_chunks = [chunk for chunk in self._chunks if chunk["project_id"] == project_id]

        scored: list[tuple[float, dict]] = []
        for chunk in scoped_chunks:
            text_tokens = {token.lower().strip(",.?!") for token in chunk["text"].split() if token}
            overlap = len(query_tokens & text_tokens)
            score = overlap / max(len(query_tokens), 1)
            scored.append((score, chunk))

        scored.sort(key=lambda item: item[0], reverse=True)
        top_chunks = scored[:top_k]

        return [
            RetrievedChunk(
                chunk_id=chunk["chunk_id"],
                source=chunk["source"],
                project_id=chunk["project_id"],
                score=round(score, 4),
                text=chunk["text"],
            )
            for score, chunk in top_chunks
        ]
