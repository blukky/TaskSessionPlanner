import { DuplicateCandidate } from "types/session";

export function DuplicateIssuesPanel({ candidates }: { candidates: DuplicateCandidate[] }) {
  return (
    <section className="panel">
      <h3>Duplicate Candidates</h3>
      {candidates.length === 0 ? <p className="muted">No duplicates found.</p> : null}
      <ul>
        {candidates.map((candidate) => (
          <li key={`${candidate.issue_key}-${candidate.action_item_title}`}>
            <span>{candidate.action_item_title}</span>
            <a href={candidate.issue_url} target="_blank" rel="noreferrer">
              {candidate.issue_key}
            </a>
            <small>{candidate.reason}</small>
          </li>
        ))}
      </ul>
    </section>
  );
}
