import { useMemo, useState } from 'react';
import AskPanel from './components/AskPanel.jsx';
import CycleChart from './components/CycleChart.jsx';
import { EventLog, Incidents } from './components/Logs.jsx';
import Metrics from './components/Metrics.jsx';
import SiteBoard from './components/SiteBoard.jsx';
import Timeline from './components/Timeline.jsx';
import { TEXT } from './i18n.js';
import { stateAt } from './replay.js';
import { usePlayhead, useReplayData } from './useReplay.js';

export default function App() {
  const [lang, setLang] = useState('en');
  const t = TEXT[lang];
  const { data, error, reload } = useReplayData();
  const head = usePlayhead(data?.duration);
  const full = useMemo(
    () => data && { ...data, slowCycles: stateAt(data, data.duration).cycles.filter((c) => c.anomaly) },
    [data],
  );
  const state = useMemo(() => data && stateAt(data, head.time), [data, head.time]);

  return (
    <main className="mx-auto max-w-6xl space-y-4 px-4 py-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">MineTrack <span className="text-warn">AI</span></h1>
          <p className="text-sm text-muted">{t.subtitle}</p>
        </div>
        <div className="flex gap-1">
          {Object.keys(TEXT).map((code) => (
            <button key={code} aria-pressed={lang === code} onClick={() => setLang(code)}
              className={`chip uppercase ${lang === code ? 'border-warn text-warn' : ''}`}>{code}</button>
          ))}
        </div>
      </header>

      {error && (
        <div className="card flex items-center gap-3">
          <p className="text-crit">{t.failed}</p>
          <button className="chip" onClick={reload}>{t.retry}</button>
        </div>
      )}
      {!error && !data && <p className="card text-muted">{t.loading}</p>}

      {full && (
        <>
          {full.simulated && <p className="rounded border border-warn/40 px-3 py-2 text-sm text-warn">{t.simulated}</p>}
          <Timeline data={full} head={head} t={t} />
          <Metrics state={state} t={t} />
          <div className="grid gap-4 lg:grid-cols-3">
            <div className="space-y-4 lg:col-span-2">
              <SiteBoard state={state} t={t} />
              <CycleChart state={state} t={t} />
              <AskPanel data={full} t={t} />
            </div>
            <div className="space-y-4">
              <Incidents data={full} state={state} head={head} t={t} />
              <EventLog data={full} state={state} t={t} />
            </div>
          </div>
        </>
      )}
    </main>
  );
}
