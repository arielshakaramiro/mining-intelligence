import { Hexagon } from 'lucide-react';
import { useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { unitName } from '../format.js';
import Info from './Info.jsx';

const PARTS = [['digging_s', 'digging', '#00F0FF'], ['swing_s', 'swing', '#7C5CFF'], ['dumping_s', 'dumping', '#FF2E97']];

export default function CyclesTab({ state, t }) {
  const [picked, setPicked] = useState(null);
  const excavators = state.units.filter((u) => u.unit_type === 'excavator').map((u) => u.unit_id);
  const unit = picked ?? excavators[0];
  const mine = state.cycles.filter((c) => c.unit_id === unit);
  const totals = mine.map((c) => c.total_s);
  const show = (value) => (totals.length ? `${value.toFixed(1)}s` : '—');
  const stats = [
    ['AVG CYCLE', show(totals.reduce((a, b) => a + b, 0) / totals.length)],
    ['MIN CYCLE', show(Math.min(...totals))],
    ['MAX CYCLE', show(Math.max(...totals))],
    ['ANOMALIES', mine.filter((c) => c.anomaly).length],
  ];
  const rows = mine.map((c, i) => ({ ...c, name: `C${i + 1}${c.anomaly ? ' !' : ''}` })).slice(-12);
  return (
    <div className="space-y-4">
      <Info t={t} id="prod" />
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="hud-panel h-fit p-2">
          <h2 className="flex items-center gap-2 p-2 font-semibold"><Hexagon size={18} aria-hidden /> EXCAVATOR LOG</h2>
          {excavators.map((id) => (
            <button key={id} aria-pressed={id === unit} onClick={() => setPicked(id)}
              className={`mb-1 flex w-full justify-between p-3 text-sm ${id === unit ? 'border-l-2 border-accent-base bg-accent-base/10' : 'text-text-muted'}`}>
              <span>{unitName(id)}</span>
              <span className="text-xs">{state.cycles.filter((c) => c.unit_id === id).length} cycles</span>
            </button>
          ))}
        </div>
        <div className="space-y-6 lg:col-span-2">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            {stats.map(([label, value]) => (
              <div key={label} className="hud-stat-box p-4">
                <p className="mb-1 text-[10px] text-text-muted">{label}</p>
                <p className="text-2xl text-white">{value}</p>
              </div>
            ))}
          </div>
          <div className="hud-panel p-5">
            <h3 className="mb-6 text-xs tracking-widest text-text-muted">CYCLE TIMELINE</h3>
            <div className="h-64">
              {rows.length === 0 ? <p className="text-text-muted">{t.noCycles}</p> : (
                <ResponsiveContainer>
                  <BarChart data={rows} margin={{ left: -20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" vertical={false} />
                    <XAxis dataKey="name" stroke="#8B949E" fontSize={10} />
                    <YAxis stroke="#8B949E" fontSize={10} />
                    <Tooltip cursor={{ fill: '#0A1D24' }} contentStyle={{ background: '#061215', border: '1px solid #00F0FF' }} />
                    <Legend />
                    {PARTS.map(([key, label, color]) => <Bar key={key} dataKey={key} name={label} stackId="a" fill={color} isAnimationActive={false} />)}
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
