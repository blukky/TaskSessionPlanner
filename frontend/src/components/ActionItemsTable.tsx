import { ActionItem } from "types/session";

export function ActionItemsTable({ items }: { items: ActionItem[] }) {
  return (
    <section className="panel">
      <h3>Пункты действий</h3>
      {items.length === 0 ? <p className="muted">Пункты действий не найдены.</p> : null}
      {items.length > 0 ? (
        <table className="data-table">
          <thead>
            <tr>
              <th>Название</th>
              <th>Исполнитель</th>
              <th>Срок</th>
              <th>Приоритет</th>
              <th>Тип</th>
              <th>Уверенность</th>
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
