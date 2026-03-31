from __future__ import annotations

from datetime import UTC, datetime

from email_validator import EmailNotValidError, validate_email

from app.core.errors import ValidationError
from app.domain.models.session import ProposedFollowUpEvent, ProposedJiraIssue, SessionState


class OutputValidator:
    def validate_jira_issue(self, issue: ProposedJiraIssue, session: SessionState) -> None:
        if not issue.title.strip():
            raise ValidationError("Название Jira-задачи не может быть пустым", {"field": "title"})
        if not issue.description.strip():
            raise ValidationError("Описание Jira-задачи не может быть пустым", {"field": "description"})

        if issue.assignee:
            try:
                validate_email(issue.assignee, check_deliverability=False)
            except EmailNotValidError as exc:
                raise ValidationError(
                    "Исполнитель Jira-задачи должен быть валидным email",
                    {"field": "assignee", "value": issue.assignee, "reason": str(exc)},
                ) from exc

    def validate_event(self, event: ProposedFollowUpEvent, session: SessionState) -> None:
        if not event.required:
            return

        if not event.title or not event.title.strip():
            raise ValidationError("Название события не может быть пустым", {"field": "title"})

        if event.start_at is None or event.end_at is None:
            raise ValidationError("Для события нужно указать время начала и окончания", {"field": "start_at/end_at"})

        if event.start_at >= event.end_at:
            raise ValidationError("Время начала события должно быть раньше времени окончания")

        now = datetime.now(UTC)
        normalized_start = event.start_at if event.start_at.tzinfo else event.start_at.replace(tzinfo=UTC)
        if normalized_start < now:
            raise ValidationError("Время начала события не может быть в прошлом")

        if not event.participants:
            raise ValidationError("Событие должно содержать участников", {"field": "participants"})

        valid_participants = {participant.email for participant in session.participants if participant.email}
        unknown = [email for email in event.participants if email not in valid_participants]
        if unknown:
            raise ValidationError(
                "Участники события должны относиться к scope текущей сессии",
                {"field": "participants", "unknown": unknown},
            )
