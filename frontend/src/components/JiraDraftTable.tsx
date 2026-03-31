import { ProposedJiraIssue } from "types/session";

export function JiraDraftTable({ issues }: { issues: ProposedJiraIssue[] }) {
  return (
    <section className="panel">
      <h3>Предложенные Jira-задачи</h3>
      {issues.length === 0 ? <p className="muted">Черновиков Jira-задач нет.</p> : null}
      {issues.length > 0 ? (
        <table className="data-table">
          <thead>
            <tr>
              <th>Название</th>
              <th>Исполнитель</th>
              <th>Приоритет</th>
              <th>Тип</th>
              <th>Дубликат</th>
            </tr>
          </thead>
          <tbody>
            {issues.map((issue, idx) => (
              <tr key={`${issue.title}-${idx}`}>
                <td>{issue.title}</td>
                <td>{issue.assignee ?? "-"}</td>
                <td>{issue.priority}</td>
                <td>{issue.issue_type}</td>
                <td>{issue.duplicate_candidate ? "Да" : "Нет"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
    </section>
  );
}
