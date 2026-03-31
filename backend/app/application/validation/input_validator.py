from __future__ import annotations

from app.core.config import Settings
from app.core.errors import ValidationError
from app.domain.models.session import SessionCreatePayload
from app.infrastructure.db.uow import UnitOfWorkFactory


class InputValidator:
    def __init__(self, settings: Settings, uow_factory: UnitOfWorkFactory) -> None:
        self.settings = settings
        self.uow_factory = uow_factory

    def validate(self, payload: SessionCreatePayload) -> None:
        if not payload.project_id.strip():
            raise ValidationError("Поле project_id обязательно", {"field": "project_id"})

        if not payload.meeting_title.strip():
            raise ValidationError("Поле meeting_title обязательно", {"field": "meeting_title"})

        if not payload.participants:
            raise ValidationError("Список участников не может быть пустым", {"field": "participants"})

        with self.uow_factory() as uow:
            project_repository = uow.organization_repository

            if not project_repository.exists(payload.project_id):
                raise ValidationError(
                    "Неизвестный project_id",
                    {"field": "project_id", "value": payload.project_id},
                )

            known_employees = project_repository.list_employees()
            if known_employees:
                allowed_account_ids = {employee.account_id for employee in known_employees}
                allowed_emails = {employee.email for employee in known_employees if employee.email}
                for participant in payload.participants:
                    if participant.jira_account_id and participant.jira_account_id not in allowed_account_ids:
                        raise ValidationError(
                            "Участник отсутствует в справочнике сотрудников Jira",
                            {"field": "participants.jira_account_id", "value": participant.jira_account_id},
                        )
                    if participant.email and participant.email not in allowed_emails:
                        raise ValidationError(
                            "Email участника отсутствует в справочнике сотрудников Jira",
                            {"field": "participants.email", "value": str(participant.email)},
                        )

        transcript_length = len(payload.transcript.strip())
        if transcript_length < self.settings.session_transcript_min_length:
            raise ValidationError(
                "Транскрипт слишком короткий",
                {
                    "field": "transcript",
                    "min_length": self.settings.session_transcript_min_length,
                    "actual_length": transcript_length,
                },
            )

        if transcript_length > self.settings.session_transcript_max_length:
            raise ValidationError(
                "Транскрипт слишком длинный",
                {
                    "field": "transcript",
                    "max_length": self.settings.session_transcript_max_length,
                    "actual_length": transcript_length,
                },
            )
