from __future__ import annotations

from app.core.config import Settings
from app.domain.models.session import AnalysisResult


class BranchDecision:
    def __init__(self, decision: str, reason: str, payload: dict | None = None) -> None:
        self.decision = decision
        self.reason = reason
        self.payload = payload or {}


class BranchLogic:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def action_items_branch(self, analysis: AnalysisResult) -> BranchDecision:
        if analysis.action_items:
            return BranchDecision(
                decision="go_to_jira_plan",
                reason=f"{len(analysis.action_items)} action items extracted",
                payload={"count": len(analysis.action_items)},
            )
        return BranchDecision(decision="skip_jira_plan", reason="No action items extracted")

    def follow_up_branch(self, analysis: AnalysisResult) -> BranchDecision:
        if analysis.follow_up_meeting.required:
            return BranchDecision(
                decision="go_to_calendar_plan",
                reason=analysis.follow_up_meeting.reason or "Follow-up required by model",
            )
        return BranchDecision(decision="skip_calendar_plan", reason="No follow-up meeting required")

    def confidence_branch(self, analysis: AnalysisResult) -> BranchDecision:
        threshold = self.settings.global_confidence_threshold
        if analysis.global_confidence < threshold:
            return BranchDecision(
                decision="await_review",
                reason=(
                    f"Global confidence {analysis.global_confidence:.2f} is below threshold {threshold:.2f}"
                ),
                payload={"threshold": threshold},
            )
        return BranchDecision(
            decision="await_human_confirmation",
            reason=(
                f"Global confidence {analysis.global_confidence:.2f} is above threshold {threshold:.2f}"
            ),
            payload={"threshold": threshold},
        )
