import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useState } from 'react';
import { unitName } from '../format.js';

const PARTS = [['digging_s', 'digging', '#2ECC71'], ['swing_s', 'swing', '#8B949E'], ['dumping_s', 'dumping', '#F5A623']];

export default function CycleChart({ state, t }) {
  const excavators = state.units.filter((u) => u.unit_type === 'excavator').map((u) => u.unit_id);
  const [picked, setPicked] = useState(null);
  const unit = picked ?? excavators[0];
  const rows = state.cycles
    .filter((c) => c.unit_id === unit)
    .map((c, i) => ({ ...c, name: `${i + 1}${c.anomaly ? ' !' : ''}` }))
    .slice(-12);
  return (
    <section className="card">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="title">{t.cycles}</h2>
        <div className="mb-3 flex gap-1">
          {excavators.map((id) => (
            <button key={id} aria-pressed={id === unit} onClick={() => setPicked(id)}
              className={`chip ${id === unit ? 'border-warn text-warn' : ''}`}>{unitName(id)}</button>
          ))}
        </div>
      </div>
      <div className="h-64">
        {rows.length === 0 ? <p className="text-sm text-muted">{t.noCycles}</p> : (
          <ResponsiveContainer>
            <BarChart data={rows} margin={{ left: -20 }}>
              <CartesianGrid stroke="#2A313C" vertical={false} />
              <XAxis dataKey="name" stroke="#8B949E" fontSize={12} />
              <YAxis stroke="#8B949E" fontSize={12} unit="s" />
              <Tooltip cursor={{ fill: '#0D1117' }} contentStyle={{ background: '#161B22', border: '1px solid #2A313C' }} />
              <Legend />
              {PARTS.map(([key, label, color]) => (
                <Bar key={key} dataKey={key} name={label} stackId="cycle" fill={color} isAnimationActive={false} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
