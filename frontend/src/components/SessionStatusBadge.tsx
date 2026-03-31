import { SessionStatus } from "types/session";

const LABELS: Record<SessionStatus, string> = {
  created: "создана",
  validating: "валидация",
  retrieving_context: "получение контекста",
  analyzing: "анализ",
  awaiting_review: "ожидает ревью",
  awaiting_confirmation: "ожидает подтверждения",
  executing_tools: "выполнение инструментов",
  completed: "завершена",
  failed: "ошибка",
};

export function SessionStatusBadge({ status }: { status: SessionStatus }) {
  return <span className={`status-badge status-${status}`}>{LABELS[status]}</span>;
}
