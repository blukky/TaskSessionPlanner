import pytest

from app.api.dependencies import Container
from app.core.config import Settings
from app.domain.enums.issue_type import IssueType
from app.domain.enums.priority import Priority
from app.domain.models.session import ActionItem, AnalysisResult, FollowUpMeetingSuggestion, SessionState


class FakeMCPClient:
    async def call_tool(self, tool_name: str, payload: dict) -> dict:
        if tool_name == "jira.search_issues":
            return {
                "issues": [
                    {
                        "key": "ALPHA-123",
                        "url": "https://jira.local/browse/ALPHA-123",
                    }
                ]
            }
        return {}


@pytest.mark.asyncio
async def test_duplicate_detection_marks_duplicate_candidates() -> None:
    container = Container(Settings(USE_IN_MEMORY_STORES=True))
    container.orchestrator.mcp_client = FakeMCPClient()

    session = SessionState(
        project_id="project-alpha",
        meeting_title="Test",
        meeting_date="2026-03-27",
        participants=[{"name": "Ivan", "email": "ivan@example.com", "role": "BE"}],
        transcript="x" * 150,
        analysis_result=AnalysisResult(
            meeting_summary="Summary",
            decisions=[],
            action_items=[
                ActionItem(
                    title="Fix API timeout",
                    description="Investigate",
                    assignee_name="Ivan",
                    assignee_email="ivan@example.com",
                    due_date=None,
                    priority=Priority.HIGH,
                    issue_type=IssueType.TASK,
                    labels=["project-alpha"],
                    confidence=0.9,
                )
            ],
            blockers=[],
            open_questions=[],
            follow_up_meeting=FollowUpMeetingSuggestion(required=False),
            global_confidence=0.95,
        ),
    )

    await container.orchestrator._prepare_jira_draft(session)

    assert len(session.proposed_jira_issues) == 1
    assert session.proposed_jira_issues[0].duplicate_candidate is True
    assert len(session.duplicate_candidates) == 1
