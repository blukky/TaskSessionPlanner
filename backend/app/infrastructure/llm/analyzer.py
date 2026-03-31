from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from app.domain.enums.issue_type import IssueType
from app.domain.enums.priority import Priority
from app.domain.models.session import ActionItem, AnalysisResult, FollowUpMeetingSuggestion


class TranscriptAnalyzer:
    async def analyze(
        self,
        project_id: str,
        meeting_title: str,
        meeting_date: datetime | date,
        participants: list[dict],
        transcript: str,
        retrieved_context: list[dict],
    ) -> AnalysisResult:
        raise NotImplementedError


class RuleBasedTranscriptAnalyzer(TranscriptAnalyzer):
    async def analyze(
        self,
        project_id: str,
        meeting_title: str,
        meeting_date: datetime | date,
        participants: list[dict],
        transcript: str,
        retrieved_context: list[dict],
    ) -> AnalysisResult:
        lowered = transcript.lower()
        lines = [line.strip(" -*\t") for line in transcript.splitlines() if line.strip()]

        decisions = [line for line in lines if "decision" in line.lower() or "decided" in line.lower()]
        blockers = [line for line in lines if "blocker" in line.lower() or "blocked" in line.lower()]
        open_questions = [line for line in lines if "?" in line or "open question" in line.lower()]

        action_lines = [
            line
            for line in lines
            if any(token in line.lower() for token in ("action", "todo", "to do", "follow up", "owner"))
        ]

        participant_by_name = {person["name"].lower(): person for person in participants}
        action_items: list[ActionItem] = []
        for index, line in enumerate(action_lines, start=1):
            assignee_name = None
            assignee_email = None
            for name, participant in participant_by_name.items():
                if name in line.lower():
                    assignee_name = participant["name"]
                    assignee_email = participant.get("email")
                    break

            priority = Priority.HIGH if "urgent" in line.lower() or "critical" in line.lower() else Priority.MEDIUM
            issue_type = IssueType.BUG if "bug" in line.lower() else IssueType.TASK
            due_date = None
            if "tomorrow" in line.lower():
                due_date = datetime.now(UTC).date() + timedelta(days=1)

            context_prefix = ""
            if retrieved_context:
                context_prefix = f"Context: {retrieved_context[0]['text']}\n"

            action_items.append(
                ActionItem(
                    title=f"{meeting_title}: action {index}",
                    description=f"{context_prefix}{line}",
                    assignee_name=assignee_name,
                    assignee_email=assignee_email,
                    due_date=due_date,
                    priority=priority,
                    issue_type=issue_type,
                    labels=[project_id, "meetingops"],
                    confidence=0.85 if assignee_email else 0.72,
                )
            )

        follow_up_required = bool(blockers or open_questions or "follow-up" in lowered or "follow up" in lowered)
        participants_emails = [person.get("email") for person in participants if person.get("email")]

        if isinstance(meeting_date, datetime):
            suggested_date = meeting_date.date() + timedelta(days=2)
        else:
            suggested_date = meeting_date + timedelta(days=2)

        follow_up = FollowUpMeetingSuggestion(
            required=follow_up_required,
            reason=(
                "Unresolved topics or blockers detected"
                if follow_up_required
                else "No unresolved follow-up signals found"
            ),
            title=f"Follow-up: {meeting_title}",
            participants=participants_emails,
            duration_minutes=30,
            suggested_date_from=suggested_date,
            suggested_date_to=suggested_date + timedelta(days=2),
            confidence=0.78 if follow_up_required else 0.92,
        )

        confidence_bases = [0.65]
        if action_items:
            confidence_bases.append(0.15)
        if decisions:
            confidence_bases.append(0.1)
        if blockers:
            confidence_bases.append(0.05)
        if retrieved_context:
            confidence_bases.append(0.05)
        global_confidence = min(0.99, sum(confidence_bases))

        return AnalysisResult(
            meeting_summary=(
                f"Meeting '{meeting_title}' analyzed for project {project_id}. "
                f"Extracted {len(action_items)} action items and {len(decisions)} decisions."
            ),
            decisions=decisions,
            action_items=action_items,
            blockers=blockers,
            open_questions=open_questions,
            follow_up_meeting=follow_up,
            global_confidence=global_confidence,
        )
