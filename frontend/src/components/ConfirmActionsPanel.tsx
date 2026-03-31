import { useMemo, useState } from "react";
import { HumanDecisionRequest } from "types/session";

interface Props {
  disabled: boolean;
  requests: HumanDecisionRequest[];
  onConfirm: (payload: {
    create_jira_issues: boolean;
    create_follow_up_meeting: boolean;
    decision_resolutions: Array<{
      decision_id: string;
      selected_option_id: string | null;
      custom_value: string | null;
    }>;
  }) => Promise<void>;
}

export function ConfirmActionsPanel({ disabled, requests, onConfirm }: Props) {
  const [createJira, setCreateJira] = useState(true);
  const [createMeeting, setCreateMeeting] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [choices, setChoices] = useState<Record<string, { selectedOptionId: string; customValue: string }>>({});

  const normalizedChoices = useMemo(() => {
    const next: Record<string, { selectedOptionId: string; customValue: string }> = { ...choices };
    for (const request of requests) {
      if (!next[request.decision_id]) {
        next[request.decision_id] = {
          selectedOptionId: request.options[0]?.option_id ?? "",
          customValue: "",
        };
      }
    }
    return next;
  }, [choices, requests]);

  const updateChoice = (decisionId: string, patch: Partial<{ selectedOptionId: string; customValue: string }>) => {
    const existing = normalizedChoices[decisionId] ?? { selectedOptionId: "", customValue: "" };
    setChoices({
      ...normalizedChoices,
      [decisionId]: {
        selectedOptionId: patch.selectedOptionId ?? existing.selectedOptionId,
        customValue: patch.customValue ?? existing.customValue,
      },
    });
  };

  const submit = async () => {
    setRunning(true);
    setError(null);
    try {
      const decision_resolutions = requests.map((request) => {
        const value = normalizedChoices[request.decision_id] ?? { selectedOptionId: "", customValue: "" };
        return {
          decision_id: request.decision_id,
          selected_option_id: value.selectedOptionId || null,
          custom_value: value.customValue.trim().length > 0 ? value.customValue.trim() : null,
        };
      });
      await onConfirm({
        create_jira_issues: createJira,
        create_follow_up_meeting: createMeeting,
        decision_resolutions,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не удалось подтвердить действия");
    } finally {
      setRunning(false);
    }
  };

  return (
    <section className="panel">
      <h3>Подтверждение действий</h3>
      <label className="checkbox-row">
        <input type="checkbox" checked={createJira} onChange={(event) => setCreateJira(event.target.checked)} />
        Отразить план Jira в этой сессии
      </label>
      <label className="checkbox-row">
        <input
          type="checkbox"
          checked={createMeeting}
          onChange={(event) => setCreateMeeting(event.target.checked)}
        />
        Отразить follow-up встречу в этой сессии
      </label>
      {requests.map((request) => (
        <div className="field-block" key={request.decision_id}>
          <span>{request.message}</span>
          <select
            value={normalizedChoices[request.decision_id]?.selectedOptionId ?? ""}
            onChange={(event) =>
              updateChoice(request.decision_id, {
                selectedOptionId: event.target.value,
              })
            }
          >
            {request.options.map((option) => (
              <option key={option.option_id} value={option.option_id}>
                {option.label}
              </option>
            ))}
          </select>
          {request.allow_custom_input ? (
            <input
              placeholder="Пользовательское значение (переопределяет выбранный вариант)"
              value={normalizedChoices[request.decision_id]?.customValue ?? ""}
              onChange={(event) =>
                updateChoice(request.decision_id, {
                  customValue: event.target.value,
                })
              }
            />
          ) : null}
        </div>
      ))}
      {error ? <div className="error-banner">{error}</div> : null}
      <button className="primary-button" type="button" disabled={disabled || running} onClick={submit}>
        {running ? "Сохранение..." : "Сохранить подтверждённые решения"}
      </button>
    </section>
  );
}
