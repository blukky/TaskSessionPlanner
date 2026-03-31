import { FormEvent, useEffect, useMemo, useState } from "react";
import { TranscriptInput } from "components/TranscriptInput";
import { JiraEmployee, Project, SessionCreateRequest } from "types/session";

interface Props {
  projects: Project[];
  employees: JiraEmployee[];
  submitting: boolean;
  error: string | null;
  onSubmit: (payload: SessionCreateRequest) => Promise<void>;
}

export function SessionForm({ projects, employees, submitting, error, onSubmit }: Props) {
  const [projectId, setProjectId] = useState(projects[0]?.project_id ?? "project-alpha");
  const [meetingTitle, setMeetingTitle] = useState("Планирование спринта");
  const [meetingDate, setMeetingDate] = useState(new Date().toISOString().slice(0, 10));
  const [processingMode, setProcessingMode] = useState<"per_message" | "with_history">("per_message");
  const [historyLimit, setHistoryLimit] = useState(5);
  const [selectedEmployees, setSelectedEmployees] = useState<string[]>([]);
  const [transcript, setTranscript] = useState("");

  useEffect(() => {
    const available = new Set(projects.map((project) => project.project_id));
    if (!available.has(projectId) && projects.length > 0) {
      setProjectId(projects[0].project_id);
    }
  }, [projectId, projects]);

  const filteredParticipants = useMemo(() => {
    return employees
      .filter((employee) => selectedEmployees.includes(employee.account_id))
      .map((employee) => ({
        name: employee.display_name,
        email: employee.email,
        role: null,
        jira_account_id: employee.account_id,
      }));
  }, [employees, selectedEmployees]);

  const toggleEmployee = (accountId: string) => {
    if (selectedEmployees.includes(accountId)) {
      setSelectedEmployees(selectedEmployees.filter((value) => value !== accountId));
      return;
    }
    setSelectedEmployees([...selectedEmployees, accountId]);
  };

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    await onSubmit({
      project_id: projectId,
      meeting_title: meetingTitle,
      meeting_date: meetingDate,
      participants: filteredParticipants,
      transcript,
      processing_mode: processingMode,
      history_limit: historyLimit,
      history_session_ids: [],
    });
  };

  return (
    <form className="stack" onSubmit={submit}>
      <div className="grid-two">
        <label className="field-block">
          <span>Проект</span>
          <select value={projectId} onChange={(event) => setProjectId(event.target.value)} required>
            {projects.map((project) => (
              <option key={project.project_id} value={project.project_id}>
                {project.name}
              </option>
            ))}
          </select>
        </label>

        <label className="field-block">
          <span>Дата встречи</span>
          <input type="date" value={meetingDate} onChange={(event) => setMeetingDate(event.target.value)} required />
        </label>
      </div>

      <label className="field-block">
        <span>Название встречи</span>
        <input value={meetingTitle} onChange={(event) => setMeetingTitle(event.target.value)} required />
      </label>

      <div className="grid-two">
        <label className="field-block">
          <span>Режим обработки</span>
          <select
            value={processingMode}
            onChange={(event) => setProcessingMode(event.target.value as "per_message" | "with_history")}
          >
            <option value="per_message">Обрабатывать каждое сообщение отдельно</option>
            <option value="with_history">Использовать историю сессий проекта</option>
          </select>
        </label>
        <label className="field-block">
          <span>Глубина истории</span>
          <input
            type="number"
            min={1}
            max={20}
            value={historyLimit}
            onChange={(event) => setHistoryLimit(Number(event.target.value) || 1)}
            disabled={processingMode !== "with_history"}
          />
        </label>
      </div>

      <div className="panel">
        <div className="panel-header">
          <h3>Участники</h3>
        </div>
        {employees.length === 0 ? (
          <p className="muted">
            Сотрудники не настроены. Добавьте вручную в настройках или синхронизируйте с Jira.
          </p>
        ) : (
          <div className="participant-pool">
            {employees.map((employee) => (
              <label className="checkbox-row" key={employee.account_id}>
                <input
                  type="checkbox"
                  checked={selectedEmployees.includes(employee.account_id)}
                  onChange={() => toggleEmployee(employee.account_id)}
                />
                {employee.display_name} {employee.email ? `(${employee.email})` : ""}
              </label>
            ))}
          </div>
        )}
      </div>
      <TranscriptInput value={transcript} onChange={setTranscript} />

      {error && <div className="error-banner">{error}</div>}

      <button
        type="submit"
        className="primary-button"
        disabled={submitting || filteredParticipants.length === 0 || employees.length === 0}
      >
        {submitting ? "Создание..." : "Создать сессию и запустить анализ"}
      </button>
    </form>
  );
}
