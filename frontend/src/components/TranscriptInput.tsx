interface Props {
  value: string;
  onChange: (next: string) => void;
}

export function TranscriptInput({ value, onChange }: Props) {
  return (
    <label className="field-block">
      <span>Транскрипт</span>
      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Вставьте транскрипт встречи..."
        rows={12}
        required
      />
    </label>
  );
}
