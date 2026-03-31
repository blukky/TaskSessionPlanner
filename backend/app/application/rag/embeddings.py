from __future__ import annotations

import hashlib


def pseudo_embedding(text: str, dimensions: int = 16) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values = [digest[index] / 255 for index in range(dimensions)]
    return values
