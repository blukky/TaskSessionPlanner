import { ActionItem } from "types/session";

export function ActionItemsTable({ items }: { items: ActionItem[] }) {
  return (
    <section className="panel">
      <h3>Action Items</h3>
      {items.length === 0 ? <p className="muted">No action items found.</p> : null}
      {items.length > 0 ? (
        <table className="data-table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Assignee</th>
              <th>Due</th>
              <th>Priority</th>
              <th>Type</th>
              <th>Confidence</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item, idx) => (
              <tr key={`${item.title}-${idx}`}>
                <td>{item.title}</td>
                <td>{item.assignee_email ?? item.assignee_name ?? "-"}</td>
                <td>{item.due_date ?? "-"}</td>
                <td>{item.priority}</td>
                <td>{item.issue_type}</td>
                <td>{item.confidence.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
    </section>
  );
}
