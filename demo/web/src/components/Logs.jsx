import { clock, unitName } from '../format.js';

export function EventLog({ data, state, t }) {
  return (
    <section className="card">
      <h2 className="title">{t.events}</h2>
      <ol className="space-y-1.5 text-sm">
        {state.recent.map((e) => (
          <li key={`${e.ts}${e.unit_id}${e.event_type}`} className="flex gap-3">
            <span className="text-muted">{clock(data, e.at)}</span>
            <span className={e.event_type === 'ppe_violation' ? 'text-crit' : ''}>
              {unitName(e.unit_id)} · {e.event_type.replace('_', ' ')}{e.phase ? `: ${e.phase}` : ''}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}

export function Incidents({ data, state, head, t }) {
  return (
    <section className="card">
      <h2 className="title">{t.incidents}</h2>
      {state.violations.length === 0 && <p className="text-sm text-muted">{t.noIncidents}</p>}
      <ul className="max-h-56 space-y-1 overflow-y-auto">
        {[...state.violations].reverse().map((v) => (
          <li key={v.id}>
            <button className="flex w-full justify-between rounded px-2 py-1 text-sm hover:bg-base"
              onClick={() => head.setTime(v.at)}>
              <span className="text-muted">{clock(data, v.at)}</span>
              <span>{unitName(v.person_track_id)}</span>
              <span className="text-crit">{v.violation_type.replace('_', ' ')}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
