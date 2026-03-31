import pytest

from app.application.validation.input_validator import InputValidator
from app.core.config import Settings
from app.core.errors import ValidationError
from app.domain.models.session import SessionCreatePayload
from app.infrastructure.db.uow import build_in_memory_uow_factory


def test_input_validator_rejects_short_transcript() -> None:
    validator = InputValidator(
        Settings(SESSION_TRANSCRIPT_MIN_LENGTH=100, USE_IN_MEMORY_STORES=True),
        build_in_memory_uow_factory(),
    )

    payload = SessionCreatePayload(
        project_id="project-alpha",
        meeting_title="Weekly Sync",
        meeting_date="2026-03-27",
        participants=[{"name": "Ivan", "email": "ivan@example.com", "role": "BE"}],
        transcript="too short",
    )

    with pytest.raises(ValidationError):
        validator.validate(payload)


def test_input_validator_rejects_unknown_project() -> None:
    validator = InputValidator(
        Settings(SESSION_TRANSCRIPT_MIN_LENGTH=10, USE_IN_MEMORY_STORES=True),
        build_in_memory_uow_factory(),
    )

    payload = SessionCreatePayload(
        project_id="project-x",
        meeting_title="Weekly Sync",
        meeting_date="2026-03-27",
        participants=[{"name": "Ivan", "email": "ivan@example.com", "role": "BE"}],
        transcript="a" * 120,
    )

    with pytest.raises(ValidationError):
        validator.validate(payload)
