import { SessionStatus } from "types/session";

const LABELS: Record<SessionStatus, string> = {
  created: "created",
  validating: "validating",
  retrieving_context: "retrieving context",
  analyzing: "analyzing",
  awaiting_review: "awaiting review",
  awaiting_confirmation: "awaiting confirmation",
  executing_tools: "executing tools",
  completed: "completed",
  failed: "failed",
};

export function SessionStatusBadge({ status }: { status: SessionStatus }) {
  return <span className={`status-badge status-${status}`}>{LABELS[status]}</span>;
}
