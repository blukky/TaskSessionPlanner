from __future__ import annotations

from datetime import UTC, datetime

from email_validator import EmailNotValidError, validate_email

from app.core.errors import ValidationError
from app.domain.models.session import ProposedFollowUpEvent, ProposedJiraIssue, SessionState


class OutputValidator:
    def validate_jira_issue(self, issue: ProposedJiraIssue, session: SessionState) -> None:
        if not issue.title.strip():
            raise ValidationError("Issue title cannot be empty", {"field": "title"})
        if not issue.description.strip():
            raise ValidationError("Issue description cannot be empty", {"field": "description"})

        if issue.assignee:
            try:
                validate_email(issue.assignee, check_deliverability=False)
            except EmailNotValidError as exc:
                raise ValidationError(
                    "Issue assignee must be valid email",
                    {"field": "assignee", "value": issue.assignee, "reason": str(exc)},
                ) from exc

    def validate_event(self, event: ProposedFollowUpEvent, session: SessionState) -> None:
        if not event.required:
            return

        if not event.title or not event.title.strip():
            raise ValidationError("Event title cannot be empty", {"field": "title"})

        if event.start_at is None or event.end_at is None:
            raise ValidationError("Event timing is required", {"field": "start_at/end_at"})

        if event.start_at >= event.end_at:
            raise ValidationError("Event start_at must be earlier than end_at")

        now = datetime.now(UTC)
        normalized_start = event.start_at if event.start_at.tzinfo else event.start_at.replace(tzinfo=UTC)
        if normalized_start < now:
            raise ValidationError("Event start_at cannot be in the past")

        if not event.participants:
            raise ValidationError("Event must include participants", {"field": "participants"})

        valid_participants = {participant.email for participant in session.participants if participant.email}
        unknown = [email for email in event.participants if email not in valid_participants]
        if unknown:
            raise ValidationError(
                "Event participants must belong to session scope",
                {"field": "participants", "unknown": unknown},
            )
