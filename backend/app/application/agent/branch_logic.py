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
                reason=f"Извлечено action items: {len(analysis.action_items)}",
                payload={"count": len(analysis.action_items)},
            )
        return BranchDecision(decision="skip_jira_plan", reason="Пункты действий не найдены")

    def follow_up_branch(self, analysis: AnalysisResult) -> BranchDecision:
        if analysis.follow_up_meeting.required:
            return BranchDecision(
                decision="go_to_calendar_plan",
                reason=analysis.follow_up_meeting.reason or "Модель определила необходимость follow-up встречи",
            )
        return BranchDecision(decision="skip_calendar_plan", reason="Дополнительная встреча не требуется")

    def confidence_branch(self, analysis: AnalysisResult) -> BranchDecision:
        threshold = self.settings.global_confidence_threshold
        if analysis.global_confidence < threshold:
            return BranchDecision(
                decision="await_review",
                reason=(
                    f"Общая уверенность {analysis.global_confidence:.2f} ниже порога {threshold:.2f}"
                ),
                payload={"threshold": threshold},
            )
        return BranchDecision(
            decision="await_human_confirmation",
            reason=(
                f"Общая уверенность {analysis.global_confidence:.2f} выше порога {threshold:.2f}"
            ),
            payload={"threshold": threshold},
        )
