import { Activity, CheckCircle, Hexagon, ShieldAlert } from 'lucide-react';
import { useState } from 'react';
import { clock, unitName } from '../format.js';
import Info from './Info.jsx';

const FEEDS = [
  ['phase', 'Phase Detection (ML)', 'phase_demo_ml.mp4'],
  ['phase_rule', 'Phase Detection (Rule)', 'phase_demo_rule.mp4'],
  ['ppe', 'PPE Compliance', 'ppe_demo.mp4'],
  ['tracking', 'Fleet Tracking', 'tracked_mining.mp4'],
];
const ZONES = [['LOADING_ZONE_01', 'Loading zone 01'], ['HAULING_ROAD_A', 'Haul road A'], [null, null]];
const CORNERS = ['left-4 top-4 border-l-2 border-t-2', 'right-4 top-4 border-r-2 border-t-2',
  'bottom-4 left-4 border-b-2 border-l-2', 'bottom-4 right-4 border-b-2 border-r-2'];

function SiteMap({ state, t }) {
  const machines = state.units.filter((u) => u.unit_type !== 'person' && u.present);
  return (
    <div className="flex min-h-96 flex-col justify-center gap-4 px-6 py-14">
      <p className="text-center text-xs text-text-muted">{t.noVideo}</p>
      <div className="grid gap-3 sm:grid-cols-3">
        {ZONES.map(([zone, name]) => (
          <div key={name ?? 'none'} className="min-h-40 border border-dashed border-accent-mid p-3">
            <p className="mb-2 text-xs text-text-muted">{name ?? t.elsewhere}</p>
            {machines.filter((u) => u.zone === zone).map((u) => (
              <div key={u.unit_id} className="mb-1 flex justify-between border border-accent-dim bg-bg-panel px-2 py-1 text-xs">
                <span className="text-white">{unitName(u.unit_id)}</span>
                <span>{u.phase ?? ''}</span>
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

export default function LiveTab({ data, state, t }) {
  const [feed, setFeed] = useState('phase');
  const [missing, setMissing] = useState({});
  const file = FEEDS.find(([id]) => id === feed)[2];
  const hasVideo = !missing[feed];
  return (
    <div className="grid gap-6 lg:grid-cols-4">
      <div className="space-y-4 lg:col-span-3">
        <div className="flex flex-col gap-3 border border-accent-dim bg-bg-secondary p-3">
          <div className="flex flex-wrap gap-2">
            {FEEDS.map(([id, label]) => (
              <button key={id} aria-pressed={feed === id} onClick={() => setFeed(id)}
                className={`border px-3 py-1 text-xs uppercase ${feed === id ? 'border-accent-base bg-accent-dim' : 'border-accent-dim text-text-muted'}`}>{label}</button>
            ))}
          </div>
          <Info t={t} id={feed} />
        </div>
        <div className="hud-panel relative bg-black p-1">
          {CORNERS.map((c) => <div key={c} className={`pointer-events-none absolute z-10 h-6 w-6 border-accent-base ${c}`} />)}
          <div className="pointer-events-none absolute left-12 top-6 z-10 text-xs opacity-70">CAM-01 / SECTOR-7G</div>
          <div className="pointer-events-none absolute right-12 top-6 z-10 border border-gray-800 bg-black/50 px-2 py-1 text-[10px] text-text-muted">
            {hasVideo ? t.recorded : t.replay}
          </div>
          {hasVideo ? (
            <video key={feed} src={`/videos/${file}`} controls autoPlay muted loop playsInline
              onError={() => setMissing((m) => ({ ...m, [feed]: true }))}
              className="aspect-video w-full object-contain" />
          ) : <SiteMap state={state} t={t} />}
        </div>
      </div>

      <div className="hud-panel flex h-[600px] flex-col">
        <div className="border-b border-accent-dim bg-accent-dim/10 p-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold uppercase"><Activity size={16} aria-hidden /> {t.events}</h2>
        </div>
        <ol className="flex flex-1 flex-col gap-2 overflow-y-auto p-3">
          {state.recent.map((e) => {
            const Icon = e.event_type.includes('violation') ? ShieldAlert : e.event_type.includes('phase') ? Hexagon : CheckCircle;
            return (
              <li key={`${e.ts}${e.unit_id}${e.event_type}`} className="border border-accent-dim bg-black/40 p-2 text-[10px]">
                <div className="flex justify-between text-text-muted"><span>{clock(data, e.at)}</span><span>{e.source}</span></div>
                <div className="mt-1 flex items-start gap-2">
                  <Icon size={12} aria-hidden className={`mt-0.5 shrink-0 ${e.event_type.includes('violation') ? 'text-[#FF3366]' : ''}`} />
                  <div>
                    <span className="font-bold uppercase text-white">{e.event_type}</span>
                    <div>{unitName(e.unit_id)}{e.phase ? ` · ${e.phase}` : ''}</div>
                  </div>
                </div>
              </li>
            );
          })}
        </ol>
      </div>
    </div>
  );
}
