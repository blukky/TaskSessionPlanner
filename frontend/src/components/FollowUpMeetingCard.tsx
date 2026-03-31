import { ProposedFollowUpEvent } from "types/session";

export function FollowUpMeetingCard({ event }: { event: ProposedFollowUpEvent | null }) {
  return (
    <section className="panel">
      <h3>Предложенная дополнительная встреча</h3>
      {!event || !event.required ? <p className="muted">Дополнительная встреча не требуется.</p> : null}
      {event?.required ? (
        <div className="stack compact">
          <p>
            <strong>Название:</strong> {event.title}
          </p>
          <p>
            <strong>Участники:</strong> {event.participants.join(", ") || "-"}
          </p>
          <p>
            <strong>Время:</strong> {event.start_at ?? "Не назначено"} - {event.end_at ?? "Не назначено"}
          </p>
          <p>
            <strong>Причина:</strong> {event.reason}
          </p>
        </div>
      ) : null}
    </section>
  );
}
