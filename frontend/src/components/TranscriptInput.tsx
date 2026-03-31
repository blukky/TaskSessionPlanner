interface Props {
  value: string;
  onChange: (next: string) => void;
}

export function TranscriptInput({ value, onChange }: Props) {
  return (
    <label className="field-block">
      <span>Transcript</span>
      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Paste meeting transcript here..."
        rows={12}
        required
      />
    </label>
  );
}
