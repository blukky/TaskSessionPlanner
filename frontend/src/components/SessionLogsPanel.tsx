export function SessionLogsPanel({
  logs,
}: {
  logs: Array<{ timestamp: string; level: string; message: string; payload: Record<string, unknown> }>;
}) {
  return (
    <section className="panel">
      <h3>Session Logs</h3>
      {logs.length === 0 ? <p className="muted">No logs yet.</p> : null}
      <ul className="logs-list">
        {logs.map((log, idx) => (
          <li key={`${log.timestamp}-${idx}`}>
            <span>{new Date(log.timestamp).toLocaleString()}</span>
            <strong>{log.level}</strong>
            <p>{log.message}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
