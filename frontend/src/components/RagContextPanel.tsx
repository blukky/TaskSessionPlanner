export function RagContextPanel({
  chunks,
}: {
  chunks: Array<{ chunk_id: string; source: string; score: number; text: string }>;
}) {
  return (
    <section className="panel">
      <h3>Контекст RAG</h3>
      {chunks.length === 0 ? <p className="muted">Пока нет извлечённых фрагментов.</p> : null}
      {chunks.map((chunk) => (
        <article className="chunk-card" key={chunk.chunk_id}>
          <header>
            <strong>{chunk.source}</strong>
            <span>{chunk.score.toFixed(2)}</span>
          </header>
          <p>{chunk.text}</p>
        </article>
      ))}
    </section>
  );
}
