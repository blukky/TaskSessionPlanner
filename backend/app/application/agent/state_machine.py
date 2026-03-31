from __future__ import annotations

from datetime import UTC, datetime

from app.domain.enums.session_status import SessionStatus
from app.domain.models.session import BranchTraceEntry, SessionState


class StateMachine:
    def transition(
        self,
        session: SessionState,
        new_status: SessionStatus,
        reason: str,
        step: str,
        input_snapshot: dict | None = None,
        decision: str | None = None,
    ) -> SessionState:
        session.status = new_status
        session.updated_at = datetime.now(UTC)
        session.branch_trace.append(
            BranchTraceEntry(
                step=step,
                state=new_status.value,
                decision=decision or new_status.value,
                reason=reason,
                input_snapshot=input_snapshot or {},
            )
        )
        return session
