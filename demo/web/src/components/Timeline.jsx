import { Pause, Play } from 'lucide-react';
import { clock } from '../format.js';

const SPEEDS = [1, 10, 30, 60];

export default function Timeline({ data, head, t }) {
  const Icon = head.playing ? Pause : Play;
  const slow = data.slowCycles;
  return (
    <section className="card flex flex-wrap items-center gap-4">
      <button className="chip flex items-center gap-2" onClick={() => head.setPlaying(!head.playing)}>
        <Icon size={16} aria-hidden /> {head.playing ? t.pause : t.play}
      </button>
      <span className="w-20 text-lg font-semibold">{clock(data, head.time)}</span>
      <div className="relative min-w-52 flex-1">
        <input
          type="range" min="0" max={data.duration} step="1" value={head.time} aria-label={t.position}
          onChange={(e) => head.setTime(Number(e.target.value))}
          className="w-full accent-warn"
        />
        <div className="pointer-events-none relative h-2" aria-hidden>
          {data.violations.map((v) => (
            <span key={`v${v.id}`} className="absolute h-2 w-0.5 bg-crit" style={{ left: `${(v.at / data.duration) * 100}%` }} />
          ))}
          {slow.map((c) => (
            <span key={`c${c.id}`} className="absolute h-2 w-0.5 bg-warn" style={{ left: `${(c.at / data.duration) * 100}%` }} />
          ))}
        </div>
      </div>
      <div className="flex gap-1">
        {SPEEDS.map((s) => (
          <button key={s} aria-pressed={head.speed === s} onClick={() => head.setSpeed(s)}
            className={`chip ${head.speed === s ? 'border-warn text-warn' : ''}`}>{s}×</button>
        ))}
      </div>
    </section>
  );
}
