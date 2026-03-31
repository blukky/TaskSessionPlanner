from __future__ import annotations

from datetime import UTC, date, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.domain.enums.issue_type import IssueType
from app.domain.enums.priority import Priority
from app.domain.enums.session_status import SessionStatus


class Participant(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    email: EmailStr | None = None
    role: str | None = None
    jira_account_id: str | None = None


class SessionProcessingMode(str, Enum):
    PER_MESSAGE = "per_message"
    WITH_HISTORY = "with_history"


class RetrievedChunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: str
    source: str
    project_id: str
    score: float
    text: str


class BranchTraceEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: str
    state: str
    decision: str
    reason: str
    input_snapshot: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ActionItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    assignee_name: str | None = None
    assignee_email: EmailStr | None = None
    due_date: date | None = None
    priority: Priority
    issue_type: IssueType
    labels: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)


class FollowUpMeetingSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    required: bool = False
    reason: str = ""
    title: str = ""
    participants: list[str] = Field(default_factory=list)
    duration_minutes: int = Field(default=30, ge=15, le=180)
    suggested_date_from: date | None = None
    suggested_date_to: date | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class AnalysisResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    meeting_summary: str
    decisions: list[str] = Field(default_factory=list)
    action_items: list[ActionItem] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    follow_up_meeting: FollowUpMeetingSuggestion = Field(
        default_factory=FollowUpMeetingSuggestion,
    )
    global_confidence: float = Field(ge=0.0, le=1.0)


class DuplicateCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_item_title: str
    issue_key: str
    issue_url: str
    reason: str


class ProposedJiraIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    description: str
    assignee: str | None = None
    due_date: date | None = None
    priority: Priority
    issue_type: IssueType
    labels: list[str] = Field(default_factory=list)
    duplicate_candidate: bool = False
    duplicate_reason: str | None = None
    duplicate_issue_key: str | None = None
    duplicate_issue_url: str | None = None


class ProposedFollowUpEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    required: bool = False
    title: str | None = None
    description: str | None = None
    participants: list[str] = Field(default_factory=list)
    duration_minutes: int | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    location: str | None = None
    reason: str | None = None


class HumanDecisionOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    option_id: str
    label: str
    value: str


class HumanDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_id: str
    kind: str
    message: str
    options: list[HumanDecisionOption] = Field(default_factory=list)
    allow_custom_input: bool = True
    required: bool = True
    context: dict[str, Any] = Field(default_factory=dict)


class HumanDecisionResolution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_id: str
    selected_option_id: str | None = None
    custom_value: str | None = None


class ToolExecutionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str
    status: str
    payload: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SessionState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID = Field(default_factory=uuid4)
    project_id: str
    meeting_title: str
    meeting_date: datetime | date
    participants: list[Participant]
    transcript: str
    processing_mode: SessionProcessingMode = SessionProcessingMode.PER_MESSAGE
    history_limit: int = Field(default=5, ge=1, le=20)
    history_session_ids: list[UUID] = Field(default_factory=list)
    status: SessionStatus = SessionStatus.CREATED
    security_flags: list[dict[str, Any]] = Field(default_factory=list)
    retrieved_context: list[RetrievedChunk] = Field(default_factory=list)
    history_context: list[dict[str, Any]] = Field(default_factory=list)
    message_analysis: list[dict[str, Any]] = Field(default_factory=list)
    analysis_result: AnalysisResult | None = None
    branch_trace: list[BranchTraceEntry] = Field(default_factory=list)
    proposed_jira_issues: list[ProposedJiraIssue] = Field(default_factory=list)
    duplicate_candidates: list[DuplicateCandidate] = Field(default_factory=list)
    proposed_follow_up_event: ProposedFollowUpEvent | None = None
    human_decision_requests: list[HumanDecisionRequest] = Field(default_factory=list)
    human_decision_resolutions: list[HumanDecisionResolution] = Field(default_factory=list)
    tool_execution_results: list[ToolExecutionResult] = Field(default_factory=list)
    errors: list[dict[str, Any]] = Field(default_factory=list)
    logs: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("project_id", "meeting_title")
    @classmethod
    def non_empty_strings(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("must not be empty")
        return normalized


class SessionCreatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str
    meeting_title: str
    meeting_date: datetime | date
    participants: list[Participant]
    transcript: str
    processing_mode: SessionProcessingMode = SessionProcessingMode.PER_MESSAGE
    history_limit: int = Field(default=5, ge=1, le=20)
    history_session_ids: list[UUID] = Field(default_factory=list)


class ConfirmActionsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    create_jira_issues: bool = True
    create_follow_up_meeting: bool = True
    decision_resolutions: list[HumanDecisionResolution] = Field(default_factory=list)
