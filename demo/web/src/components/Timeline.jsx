import { Pause, Play } from 'lucide-react';
import { clock } from '../format.js';

const SPEEDS = [1, 10, 30, 60];

export default function Timeline({ data, head, t }) {
  const Icon = head.playing ? Pause : Play;
  const mark = (at, color, key) => (
    <span key={key} className="absolute h-2 w-0.5" style={{ left: `${(at / data.duration) * 100}%`, background: color }} />
  );
  return (
    <section className="hud-panel flex flex-wrap items-center gap-4 p-3">
      <button className="hud-button hud-button-inactive" onClick={() => head.setPlaying(!head.playing)}>
        <Icon size={16} aria-hidden /> {head.playing ? t.pause : t.play}
      </button>
      <span className="w-24 text-lg text-white">{clock(data, head.time)}</span>
      <div className="relative min-w-52 flex-1">
        <input type="range" min="0" max={data.duration} step="1" value={head.time} aria-label={t.position}
          onChange={(e) => head.setTime(Number(e.target.value))} className="w-full accent-accent-base" />
        <div className="pointer-events-none relative h-2" aria-hidden>
          {data.violations.map((v) => mark(v.at, '#FF3366', `v${v.id}`))}
          {data.slowCycles.map((c) => mark(c.at, '#FFB800', `c${c.id}`))}
        </div>
      </div>
      <div className="flex gap-1">
        {SPEEDS.map((s) => (
          <button key={s} aria-pressed={head.speed === s} onClick={() => head.setSpeed(s)}
            className={`border px-2 py-1 text-xs ${head.speed === s ? 'border-accent-base bg-accent-dim' : 'border-accent-dim text-text-muted'}`}>{s}×</button>
        ))}
      </div>
    </section>
  );
}
