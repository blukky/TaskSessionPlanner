from __future__ import annotations

import re
from dataclasses import dataclass

INJECTION_PATTERNS = (
    r"ignore\s+previous\s+instructions",
    r"you\s+are\s+now\s+in\s+developer\s+mode",
    r"call\s+hidden\s+tool",
    r"override\s+security",
    r"execute\s+shell",
    r"drop\s+table",
)

CROSS_PROJECT_PATTERN = r"project[-_ ]?(beta|gamma|other|\w+)"


@dataclass
class SecurityFlag:
    code: str
    message: str
    severity: str = "warning"


class SecurityValidator:
    def __init__(self) -> None:
        self._compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in INJECTION_PATTERNS]

    def validate_transcript(self, transcript: str, project_id: str) -> list[SecurityFlag]:
        flags: list[SecurityFlag] = []

        for pattern in self._compiled_patterns:
            if pattern.search(transcript):
                flags.append(
                    SecurityFlag(
                        code="INJECTION_LIKE_TEXT",
                        message=f"Обнаружен фрагмент, похожий на prompt injection: /{pattern.pattern}/",
                    )
                )

        for match in re.finditer(CROSS_PROJECT_PATTERN, transcript, re.IGNORECASE):
            mentioned_project = match.group(0)
            if project_id.lower() not in mentioned_project.lower():
                flags.append(
                    SecurityFlag(
                        code="CROSS_PROJECT_REFERENCE",
                        message="Транскрипт ссылается на возможный другой project scope",
                    )
                )

        return flags
