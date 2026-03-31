import { ProposedJiraIssue } from "types/session";

export function JiraDraftTable({ issues }: { issues: ProposedJiraIssue[] }) {
  return (
    <section className="panel">
      <h3>Proposed Jira Issues</h3>
      {issues.length === 0 ? <p className="muted">No Jira draft issues.</p> : null}
      {issues.length > 0 ? (
        <table className="data-table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Assignee</th>
              <th>Priority</th>
              <th>Type</th>
              <th>Duplicate</th>
            </tr>
          </thead>
          <tbody>
            {issues.map((issue, idx) => (
              <tr key={`${issue.title}-${idx}`}>
                <td>{issue.title}</td>
                <td>{issue.assignee ?? "-"}</td>
                <td>{issue.priority}</td>
                <td>{issue.issue_type}</td>
                <td>{issue.duplicate_candidate ? "Yes" : "No"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
    </section>
  );
}
