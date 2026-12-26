import { Activity, CheckCircle, Hexagon, ShieldAlert } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { detect } from '../detector.js';
import { draw } from '../draw.js';
import { FOOTAGE } from '../footage.js';
import { clock, unitName } from '../format.js';
import Info from './Info.jsx';

// Output pipeline lama; tombolnya hanya muncul kalau file-nya ada di public/videos/.
const PIPELINE = [
  { id: 'phase', label: 'Phase Detection (ML)', src: '/videos/phase_demo_ml.mp4' },
  { id: 'phase_rule', label: 'Phase Detection (Rule)', src: '/videos/phase_demo_rule.mp4' },
  { id: 'ppe', label: 'PPE Compliance', src: '/videos/ppe_demo.mp4' },
  { id: 'tracking', label: 'Fleet Tracking', src: '/videos/tracked_mining.mp4' },
];
const ZONES = [['LOADING_ZONE_01', 'Loading zone 01'], ['HAULING_ROAD_A', 'Haul road A'], [null, null]];
const CORNERS = ['left-4 top-4 border-l-2 border-t-2', 'right-4 top-4 border-r-2 border-t-2',
  'bottom-4 left-4 border-b-2 border-l-2', 'bottom-4 right-4 border-b-2 border-r-2'];

function Corners() {
  return CORNERS.map((c) => <div key={c} className={`pointer-events-none absolute z-10 h-6 w-6 border-accent-base ${c}`} />);
}

function SiteMap({ state, t }) {
  const machines = state.units.filter((u) => u.unit_type !== 'person' && u.present);
  return (
    <div className="flex min-h-96 flex-col justify-center gap-4 px-6 py-14">
      <p className="text-center text-xs text-text-muted">{t.mapNote}</p>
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

function Player({ item, t }) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [on, setOn] = useState(false); // model 12 MB baru dimuat kalau diminta
  const [result, setResult] = useState(null);
  const [failed, setFailed] = useState('');

  useEffect(() => {
    if (!on) return undefined;
    let alive = true;
    let last = -1;
    (async () => {
      while (alive) {
        const video = videoRef.current;
        if (video && video.readyState >= 2 && video.currentTime !== last) {
          last = video.currentTime;
          try {
            const { found, ms } = await detect(video, video.videoWidth, video.videoHeight);
            if (!alive) return;
            draw(canvasRef.current, video, video.videoWidth, video.videoHeight, found);
            setResult({ count: found.length, ms });
          } catch {
            if (alive) { setFailed(t.detectFailed); setOn(false); }
            return;
          }
        }
        await new Promise((resolve) => setTimeout(resolve, 60)); // beri napas ke UI
      }
    })();
    return () => { alive = false; };
  }, [on, t]);

  return (
    <div>
      <div className="relative">
        <Corners />
        {/* crossOrigin diperlukan agar piksel video dari Wikimedia bisa dibaca model */}
        <video ref={videoRef} src={item.src} crossOrigin="anonymous" controls autoPlay muted loop playsInline
          onError={() => setFailed(t.videoFailed)} className="aspect-video w-full object-contain" />
        {on && <canvas ref={canvasRef} className={`pointer-events-none absolute inset-0 h-full w-full object-contain ${result ? '' : 'hidden'}`} />}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3 p-3 text-xs">
        <button aria-pressed={on} onClick={() => { setOn(!on); setResult(null); setFailed(''); }}
          className={`border px-3 py-1 uppercase ${on ? 'border-accent-base bg-accent-dim' : 'border-accent-mid'}`}>
          {on ? t.stopDetect : t.runDetect}
        </button>
        <span className="text-text-muted">
          {failed || (on ? (result ? `${result.count} ${t.objects} · ${result.ms} ms / frame` : t.loadingModel) : '')}
        </span>
        {item.page && (
          <a href={item.page} target="_blank" rel="noreferrer" className="text-text-muted underline">
            {t.footageBy} {item.author} · CC BY-SA 4.0 · Wikimedia Commons
          </a>
        )}
      </div>
    </div>
  );
}

export default function LiveTab({ data, state, t }) {
  const [feed, setFeed] = useState(FOOTAGE[0].id);
  const [own, setOwn] = useState([]);

  useEffect(() => {
    Promise.all(PIPELINE.map((item) => fetch(item.src, { method: 'HEAD' })
      .then((r) => (r.ok && r.headers.get('content-type')?.startsWith('video') ? item : null))
      .catch(() => null)))
      .then((found) => setOwn(found.filter(Boolean)));
  }, []);

  const feeds = [...own, ...FOOTAGE, { id: 'map', label: t.site }];
  const item = feeds.find((f) => f.id === feed) ?? feeds[0];
  return (
    <div className="grid gap-6 lg:grid-cols-4">
      <div className="space-y-4 lg:col-span-3">
        <div className="flex flex-col gap-3 border border-accent-dim bg-bg-secondary p-3">
          <div className="flex flex-wrap gap-2">
            {feeds.map(({ id, label }) => (
              <button key={id} aria-pressed={item.id === id} onClick={() => setFeed(id)}
                className={`border px-3 py-1 text-xs uppercase ${item.id === id ? 'border-accent-base bg-accent-dim' : 'border-accent-dim text-text-muted'}`}>{label}</button>
            ))}
          </div>
          <Info t={t} id={item.page ? 'footage' : item.id} />
        </div>
        <div className="hud-panel relative bg-black p-1">
          {!item.src && <Corners />}
          <div className="pointer-events-none absolute right-12 top-6 z-10 border border-gray-800 bg-black/50 px-2 py-1 text-[10px] text-text-muted">
            {item.page ? t.sample : item.src ? t.recorded : t.replay}
          </div>
          {item.src ? <Player key={item.id} item={item} t={t} /> : <SiteMap state={state} t={t} />}
        </div>
      </div>

      <div className="hud-panel flex h-[600px] flex-col">
        <div className="border-b border-accent-dim bg-accent-dim/10 p-4">
          <h2 className="flex items-center gap-2 text-sm font-semibold uppercase"><Activity size={16} aria-hidden /> {t.events}</h2>
          <p className="mt-1 text-[10px] text-text-muted">{t.eventsNote}</p>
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
