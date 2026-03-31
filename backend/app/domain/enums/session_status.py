from enum import Enum


class SessionStatus(str, Enum):
    CREATED = "created"
    VALIDATING = "validating"
    RETRIEVING_CONTEXT = "retrieving_context"
    ANALYZING = "analyzing"
    AWAITING_REVIEW = "awaiting_review"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    EXECUTING_TOOLS = "executing_tools"
    COMPLETED = "completed"
    FAILED = "failed"
