import { Link, useParams } from "react-router-dom";
import { confirmSession } from "api/client";
import { ActionItemsTable } from "components/ActionItemsTable";
import { AgentTracePanel } from "components/AgentTracePanel";
import { AnalysisSummaryCard } from "components/AnalysisSummaryCard";
import { ConfirmActionsPanel } from "components/ConfirmActionsPanel";
import { DuplicateIssuesPanel } from "components/DuplicateIssuesPanel";
import { FollowUpMeetingCard } from "components/FollowUpMeetingCard";
import { JiraDraftTable } from "components/JiraDraftTable";
import { RagContextPanel } from "components/RagContextPanel";
import { SecurityWarningsPanel } from "components/SecurityWarningsPanel";
import { SessionLogsPanel } from "components/SessionLogsPanel";
import { SessionStatusBadge } from "components/SessionStatusBadge";
import { ToolExecutionPanel } from "components/ToolExecutionPanel";
import { usePollingSession } from "hooks/usePollingSession";

export function SessionDetailsPage() {
  const { id } = useParams();
  const { session, setSession, loading, error } = usePollingSession(id);

  const handleConfirm = async (payload: {
    create_jira_issues: boolean;
    create_follow_up_meeting: boolean;
    decision_resolutions: Array<{
      decision_id: string;
      selected_option_id: string | null;
      custom_value: string | null;
    }>;
  }) => {
    if (!id) {
      return;
    }
    const updated = await confirmSession(id, payload);
    setSession(updated);
  };

  return (
    <main className="layout stack">
      <header className="page-header">
        <h1>Детали сессии</h1>
        <Link to="/" className="secondary-link">
          Назад в дашборд
        </Link>
      </header>

      {loading ? <p className="muted">Загрузка сессии...</p> : null}
      {error ? <p className="error-banner">{error}</p> : null}

      {session ? (
        <>
          <section className="panel row-between">
            <div>
              <h2>{session.meeting_title}</h2>
              <p className="muted">
                {session.project_id} · режим:{" "}
                {session.processing_mode === "with_history" ? "с историей" : "по сообщениям"}
                {session.processing_mode === "with_history"
                  ? ` · использовано сессий истории: ${session.history_context.length}`
                  : ""}
              </p>
            </div>
            <SessionStatusBadge status={session.status} />
          </section>

          <SecurityWarningsPanel flags={session.security_flags} />
          <RagContextPanel chunks={session.retrieved_context} />
          <AnalysisSummaryCard analysis={session.analysis_result} />
          <ActionItemsTable items={session.analysis_result?.action_items ?? []} />
          <JiraDraftTable issues={session.proposed_jira_issues} />
          <DuplicateIssuesPanel candidates={session.duplicate_candidates} />
          <FollowUpMeetingCard event={session.proposed_follow_up_event} />
          <AgentTracePanel trace={session.branch_trace} />
          <ToolExecutionPanel results={session.tool_execution_results} />
          <SessionLogsPanel logs={session.logs} />

          {session.status === "awaiting_confirmation" || session.status === "awaiting_review" ? (
            <ConfirmActionsPanel
              disabled={false}
              requests={session.human_decision_requests}
              onConfirm={handleConfirm}
            />
          ) : null}
        </>
      ) : null}
    </main>
  );
}
