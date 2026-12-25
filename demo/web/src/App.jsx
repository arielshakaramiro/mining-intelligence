import { Activity, HardHat, LineChart, MessageSquare, ScanSearch, ShieldAlert, Video } from 'lucide-react';
import { useMemo, useState } from 'react';
import AgentTab from './components/AgentTab.jsx';
import ComplianceTab from './components/ComplianceTab.jsx';
import CyclesTab from './components/CyclesTab.jsx';
import DetectTab from './components/DetectTab.jsx';
import LiveTab from './components/LiveTab.jsx';
import TelemetryTab from './components/TelemetryTab.jsx';
import Timeline from './components/Timeline.jsx';
import { TEXT } from './i18n.js';
import { stateAt } from './replay.js';
import { usePlayhead, useReplayData } from './useReplay.js';

const TABS = [
  ['live', Video, LiveTab],
  ['fleet', Activity, TelemetryTab],
  ['prod', LineChart, CyclesTab],
  ['safety', ShieldAlert, ComplianceTab],
  ['agent', MessageSquare, AgentTab],
  ['detect', ScanSearch, DetectTab],
];

export default function App() {
  const [lang, setLang] = useState('en');
  const [tab, setTab] = useState('live');
  const [chat, setChat] = useState([]); // disimpan di sini agar tidak hilang saat ganti tab
  const t = TEXT[lang];
  const { data, error, reload } = useReplayData();
  const head = usePlayhead(data?.duration);
  const full = useMemo(
    () => data && { ...data, slowCycles: stateAt(data, data.duration).cycles.filter((c) => c.anomaly) },
    [data],
  );
  const state = useMemo(() => data && stateAt(data, head.time), [data, head.time]);
  const Current = TABS.find(([id]) => id === tab)[2];

  return (
    <div className="min-h-screen">
      <nav className="sticky top-0 z-50 border-b border-gray-800 bg-bg-secondary/80 backdrop-blur-lg">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-accent-base">
              <HardHat className="h-5 w-5 text-black" />
            </div>
            <span className="text-xl font-bold tracking-tight text-white">
              MINE<span className="text-accent-base">TRACK</span>{' '}
              <span className="rounded border border-gray-700 px-1.5 py-0.5 align-top text-xs text-gray-400">OS v1.0</span>
            </span>
          </div>
          <div className="flex items-center gap-4">
            <div className="flex overflow-hidden rounded border border-gray-800 bg-bg-panel text-xs">
              {Object.keys(TEXT).map((code) => (
                <button key={code} aria-pressed={lang === code} onClick={() => setLang(code)}
                  className={`px-2 py-1 uppercase ${lang === code ? 'bg-accent-base font-bold text-bg-primary' : 'text-text-muted'}`}>{code}</button>
              ))}
            </div>
            <span className="hidden rounded-full border border-accent-base/30 bg-accent-base/5 px-3 py-1.5 text-xs shadow-neon sm:block">{t.replay}</span>
          </div>
        </div>
      </nav>

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="mb-6 flex flex-wrap gap-3">
          {TABS.map(([id, Icon]) => (
            <button key={id} aria-pressed={tab === id} onClick={() => setTab(id)}
              className={`hud-button ${tab === id ? 'hud-button-active' : 'hud-button-inactive'}`}>
              <Icon size={16} aria-hidden /> {t.tabs[id]}
            </button>
          ))}
        </div>

        {tab === 'detect' && <DetectTab t={t} />}

        {error && (
          <div className="hud-panel flex items-center gap-3 p-4">
            <p className="text-[#FF3366]">{t.failed}</p>
            <button className="hud-button hud-button-inactive" onClick={reload}>{t.retry}</button>
          </div>
        )}
        {!error && !data && <p className="hud-panel animate-pulse p-4 text-text-muted">{t.loading}</p>}

        {full && tab !== 'detect' && (
          <div className="space-y-4">
            {full.simulated && <p className="border-l-2 border-[#FFB800] bg-bg-panel p-2 text-xs text-[#FFB800]">{t.simulated}</p>}
            <Timeline data={full} head={head} t={t} />
            <Current data={full} state={state} head={head} t={t} chat={chat} setChat={setChat} />
          </div>
        )}
      </main>
    </div>
  );
}
