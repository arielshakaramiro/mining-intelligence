import { unitName } from '../format.js';

const ZONES = ['LOADING_ZONE_01', 'HAULING_ROAD_A', null];
const NAMES = { LOADING_ZONE_01: 'Loading zone 01', HAULING_ROAD_A: 'Haul road A' };

export default function SiteBoard({ state, t }) {
  const machines = state.units.filter((u) => u.unit_type !== 'person');
  return (
    <section className="card">
      <h2 className="title">{t.site}</h2>
      <div className="grid gap-3 sm:grid-cols-3">
        {ZONES.map((zone) => {
          const here = machines.filter((u) => u.present && u.zone === zone);
          return (
            <div key={zone ?? 'none'} className="min-h-32 rounded border border-dashed border-line p-3">
              <p className="mb-2 text-xs text-muted">{zone ? NAMES[zone] : t.elsewhere}</p>
              {here.length === 0 && <p className="text-xs text-muted">{t.empty}</p>}
              <ul className="space-y-1">
                {here.map((u) => (
                  <li key={u.unit_id} className="flex justify-between gap-2 rounded bg-base px-2 py-1 text-sm">
                    <span>{unitName(u.unit_id)}</span>
                    {u.phase && <span className={u.phase === 'idle' ? 'text-warn' : 'text-ok'}>{u.phase}</span>}
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
      <h3 className="title mt-5">{t.utilization}</h3>
      <ul className="grid gap-x-6 gap-y-2 sm:grid-cols-2">
        {machines.map((u) => (
          <li key={u.unit_id} className="flex items-center gap-3 text-sm">
            <span className="w-28">{unitName(u.unit_id)}</span>
            <span className="h-1.5 flex-1 rounded bg-base" aria-hidden>
              <span className="block h-full rounded bg-ok" style={{ width: `${u.utilization}%` }} />
            </span>
            <span className="w-10 text-right text-muted">{u.utilization}%</span>
          </li>
        ))}
      </ul>
      <p className="mt-3 text-xs text-muted">{t.hint}</p>
    </section>
  );
}
