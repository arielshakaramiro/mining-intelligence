import { Activity, Clock, HardHat, Hexagon, Truck } from 'lucide-react';
import { useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { unitName } from '../format.js';
import Info from './Info.jsx';

const ICON = { excavator: Hexagon, person: HardHat, dump_truck: Truck };

export default function TelemetryTab({ state, t }) {
  const [picked, setPicked] = useState(null);
  const machines = state.units.filter((u) => u.unit_type !== 'person');
  const unit = machines.find((u) => u.unit_id === picked) ?? machines[0];
  const zones = Object.entries(unit.dwell).map(([name, value]) => ({ name, seconds: Math.round(value) }));
  const stats = [
    [t.utilization, `${unit.utilization}%`, Activity],
    ['ACTIVE TIME', `${unit.activeSec} s`, Clock],
    ['STATUS', unit.running ? 'ONLINE' : 'STANDBY', null],
  ];
  return (
    <div className="space-y-4">
      <Info t={t} id="fleet" />
      <div className="grid gap-6 lg:grid-cols-4">
        <div className="hud-panel h-fit p-2">
          {['dump_truck', 'excavator'].map((type) => {
            const Icon = ICON[type];
            const group = machines.filter((u) => u.unit_type === type);
            return (
              <div key={type} className="mb-4">
                <div className="mb-2 flex items-center gap-2 border-b border-gray-800 pb-1 text-[10px] font-bold uppercase text-text-muted">
                  <Icon size={12} aria-hidden /> {type.replace('_', ' ')} ({group.length})
                </div>
                {group.map((u) => (
                  <button key={u.unit_id} aria-pressed={u === unit} onClick={() => setPicked(u.unit_id)}
                    className={`mb-1 block w-full p-2 text-left text-xs ${u === unit ? 'border-l-2 border-accent-base bg-accent-dim' : 'text-text-muted'}`}>
                    {unitName(u.unit_id)}
                  </button>
                ))}
              </div>
            );
          })}
        </div>
        <div className="space-y-6 lg:col-span-3">
          <div className="grid gap-4 md:grid-cols-3">
            {stats.map(([label, value, Icon]) => (
              <div key={label} className="hud-stat-box">
                <div className="flex justify-between">
                  <div>
                    <p className="mb-1 text-xs uppercase tracking-widest text-text-muted">{label}</p>
                    <p className="text-3xl text-white">{value}</p>
                  </div>
                  {Icon && <Icon aria-hidden />}
                </div>
              </div>
            ))}
          </div>
          <div className="hud-panel p-5">
            <h3 className="mb-6 text-xs tracking-widest text-text-muted">DWELL TIME BY ZONE (S)</h3>
            <div className="h-72">
              {zones.length === 0 ? <p className="text-text-muted">[NO_ZONE_DATA]</p> : (
                <ResponsiveContainer>
                  <BarChart data={zones} layout="vertical" margin={{ left: 60 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#2D3748" horizontal={false} />
                    <XAxis type="number" stroke="#8B949E" fontSize={12} />
                    <YAxis dataKey="name" type="category" stroke="#8B949E" fontSize={11} width={110} />
                    <Tooltip cursor={{ fill: '#0A1D24' }} contentStyle={{ background: '#061215', border: '1px solid #00F0FF' }} />
                    <Bar dataKey="seconds" fill="#00F0FF" isAnimationActive={false} />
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
