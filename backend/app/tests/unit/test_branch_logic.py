from app.application.agent.branch_logic import BranchLogic
from app.core.config import Settings
from app.domain.enums.issue_type import IssueType
from app.domain.enums.priority import Priority
from app.domain.models.session import ActionItem, AnalysisResult, FollowUpMeetingSuggestion


def test_branch_logic_confidence_low() -> None:
    logic = BranchLogic(Settings(GLOBAL_CONFIDENCE_THRESHOLD=0.85, USE_IN_MEMORY_STORES=True))
    analysis = AnalysisResult(
        meeting_summary="summary",
        decisions=[],
        action_items=[],
        blockers=[],
        open_questions=[],
        follow_up_meeting=FollowUpMeetingSuggestion(required=False),
        global_confidence=0.72,
    )

    decision = logic.confidence_branch(analysis)
    assert decision.decision == "await_review"


def test_branch_logic_action_items_found() -> None:
    logic = BranchLogic(Settings(USE_IN_MEMORY_STORES=True))
    analysis = AnalysisResult(
        meeting_summary="summary",
        decisions=[],
        action_items=[
            ActionItem(
                title="Task",
                description="Do it",
                assignee_name="Ivan",
                assignee_email="ivan@example.com",
                due_date=None,
                priority=Priority.MEDIUM,
                issue_type=IssueType.TASK,
                labels=[],
                confidence=0.8,
            )
        ],
        blockers=[],
        open_questions=[],
        follow_up_meeting=FollowUpMeetingSuggestion(required=False),
        global_confidence=0.9,
    )

    decision = logic.action_items_branch(analysis)
    assert decision.decision == "go_to_jira_plan"
