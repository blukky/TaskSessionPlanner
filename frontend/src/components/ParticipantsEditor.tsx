import { Participant } from "types/session";

interface Props {
  value: Participant[];
  onChange: (next: Participant[]) => void;
}

export function ParticipantsEditor({ value, onChange }: Props) {
  const update = (index: number, field: keyof Participant, fieldValue: string) => {
    const next = [...value];
    const current = { ...next[index] };
    if (field === "name") {
      current.name = fieldValue;
    }
    if (field === "email") {
      current.email = fieldValue.length === 0 ? null : fieldValue;
    }
    if (field === "role") {
      current.role = fieldValue.length === 0 ? null : fieldValue;
    }
    next[index] = current;
    onChange(next);
  };

  const addParticipant = () => {
    onChange([...value, { name: "", email: null, role: null }]);
  };

  const removeParticipant = (index: number) => {
    onChange(value.filter((_, idx) => idx !== index));
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <h3>Participants</h3>
        <button type="button" className="ghost-button" onClick={addParticipant}>
          Add participant
        </button>
      </div>
      {value.map((participant, index) => (
        <div className="participant-row" key={`${participant.name}-${index}`}>
          <input
            placeholder="Name"
            value={participant.name}
            onChange={(event) => update(index, "name", event.target.value)}
            required
          />
          <input
            placeholder="Email"
            value={participant.email ?? ""}
            onChange={(event) => update(index, "email", event.target.value)}
          />
          <input
            placeholder="Role"
            value={participant.role ?? ""}
            onChange={(event) => update(index, "role", event.target.value)}
          />
          <button type="button" className="danger-button" onClick={() => removeParticipant(index)}>
            Remove
          </button>
        </div>
      ))}
    </div>
  );
}
