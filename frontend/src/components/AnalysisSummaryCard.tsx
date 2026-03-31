import { AnalysisResult } from "types/session";

export function AnalysisSummaryCard({ analysis }: { analysis: AnalysisResult | null }) {
  if (!analysis) {
    return (
      <section className="panel">
        <h3>Summary</h3>
        <p className="muted">Analysis is not available yet.</p>
      </section>
    );
  }

  return (
    <section className="panel">
      <h3>Summary</h3>
      <p>{analysis.meeting_summary}</p>
      <p>
        <strong>Global confidence:</strong> {analysis.global_confidence.toFixed(2)}
      </p>
      <h4>Decisions</h4>
      <ul>
        {analysis.decisions.map((decision, idx) => (
          <li key={`${decision}-${idx}`}>{decision}</li>
        ))}
      </ul>
    </section>
  );
}
