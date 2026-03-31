import { BranchTraceEntry } from "types/session";

export function AgentTracePanel({ trace }: { trace: BranchTraceEntry[] }) {
  return (
    <section className="panel">
      <h3>Trace агента</h3>
      {trace.length === 0 ? <p className="muted">Трейс пока пуст.</p> : null}
      <ul className="trace-list">
        {trace.map((entry, idx) => (
          <li key={`${entry.step}-${idx}`}>
            <strong>{entry.step}</strong>
            <span>{entry.state}</span>
            <span>{entry.decision}</span>
            <p>{entry.reason}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
