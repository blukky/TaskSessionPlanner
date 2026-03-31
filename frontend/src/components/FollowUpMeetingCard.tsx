import { ProposedFollowUpEvent } from "types/session";

export function FollowUpMeetingCard({ event }: { event: ProposedFollowUpEvent | null }) {
  return (
    <section className="panel">
      <h3>Proposed Follow-up Meeting</h3>
      {!event || !event.required ? <p className="muted">No follow-up required.</p> : null}
      {event?.required ? (
        <div className="stack compact">
          <p>
            <strong>Title:</strong> {event.title}
          </p>
          <p>
            <strong>Participants:</strong> {event.participants.join(", ") || "-"}
          </p>
          <p>
            <strong>Time:</strong> {event.start_at ?? "TBD"} - {event.end_at ?? "TBD"}
          </p>
          <p>
            <strong>Reason:</strong> {event.reason}
          </p>
        </div>
      ) : null}
    </section>
  );
}
