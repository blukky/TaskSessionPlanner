import { ToolExecutionResult } from "types/session";

export function ToolExecutionPanel({ results }: { results: ToolExecutionResult[] }) {
  return (
    <section className="panel">
      <h3>Статус выполнения инструментов</h3>
      {results.length === 0 ? <p className="muted">Инструменты ещё не выполнялись.</p> : null}
      <ul>
        {results.map((result, idx) => (
          <li key={`${result.tool_name}-${idx}`}>
            <strong>{result.tool_name}</strong> {result.status}
          </li>
        ))}
      </ul>
    </section>
  );
}
