import { DEPARTMENTS } from "../format";
import type { Client, Department } from "../types";

/** One dropdown of every client, grouped by department. The department asked for comes first. */
export default function ClientSelect({ clients, value, onChange, prefer, empty = "— Choose a client —", ariaLabel }: {
  clients: Client[] | null | undefined; value: number | string | null | undefined; onChange: (id: number | null) => void;
  prefer?: Department; empty?: string; ariaLabel?: string;
}) {
  const list = clients || [];
  const order = prefer ? [...DEPARTMENTS.filter((d) => d.key === prefer), ...DEPARTMENTS.filter((d) => d.key !== prefer)] : DEPARTMENTS;
  const untagged = list.filter((c) => !(c.departments || []).length);
  return (
    <select aria-label={ariaLabel} value={value ?? ""} onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}>
      <option value="">{empty}</option>
      {order.map((d) => {
        const group = list.filter((c) => (c.departments || []).includes(d.key));
        return group.length ? (
          <optgroup key={d.key} label={d.label}>
            {group.map((c) => <option key={`${d.key}-${c.id}`} value={c.id}>{c.company}</option>)}
          </optgroup>
        ) : null;
      })}
      {untagged.length > 0 && (
        <optgroup label="Other clients">
          {untagged.map((c) => <option key={`o-${c.id}`} value={c.id}>{c.company}</option>)}
        </optgroup>
      )}
    </select>
  );
}
