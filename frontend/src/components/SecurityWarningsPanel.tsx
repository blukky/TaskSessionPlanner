export function SecurityWarningsPanel({
  flags,
}: {
  flags: Array<{ code: string; message: string; severity: string }>;
}) {
  return (
    <section className="panel">
      <h3>Security Warnings</h3>
      {flags.length === 0 ? <p className="muted">No warnings.</p> : null}
      <ul>
        {flags.map((flag, idx) => (
          <li key={`${flag.code}-${idx}`}>
            <strong>{flag.code}</strong>: {flag.message}
          </li>
        ))}
      </ul>
    </section>
  );
}
