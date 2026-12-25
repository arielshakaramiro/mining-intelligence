import { AlertOctagon, ShieldAlert } from 'lucide-react';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { clock, unitName } from '../format.js';
import Info from './Info.jsx';

const COLORS = ['#00F0FF', '#7C5CFF', '#FF2E97'];

export default function ComplianceTab({ data, state, head, t }) {
  const counts = {};
  for (const v of state.violations) counts[v.violation_type] = (counts[v.violation_type] ?? 0) + 1;
  const pie = Object.entries(counts).map(([name, value]) => ({ name: name.replace('_', ' '), value }));
  return (
    <div className="space-y-6">
      <Info t={t} id="safety" />
      <div className="grid gap-6 md:grid-cols-3">
        <div className="hud-stat-box flex items-center gap-4">
          <ShieldAlert className="h-8 w-8" aria-hidden />
          <div>
            <p className="text-xs tracking-widest text-text-muted">CRITICAL INFRACTIONS</p>
            <p className="text-3xl text-white">{state.violations.length}</p>
          </div>
        </div>
        <div className="hud-panel flex items-center p-5 md:col-span-2">
          <div className="h-32 w-1/2">
            {pie.length === 0 ? <p className="text-text-muted">[NO_INFRACTIONS]</p> : (
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={pie} dataKey="value" innerRadius={30} outerRadius={50} paddingAngle={5} isAnimationActive={false}>
                    {pie.map((d, i) => <Cell key={d.name} fill={COLORS[i % COLORS.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#061215', border: '1px solid #00F0FF' }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
          <ul className="w-1/2 space-y-2 text-sm">
            {pie.map((d, i) => (
              <li key={d.name} className="flex justify-between border-b border-gray-800 pb-1 uppercase">
                <span style={{ color: COLORS[i % COLORS.length] }}>{d.name}</span><span>{d.value}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
      <div className="hud-panel p-5">
        <h3 className="mb-4 flex items-center gap-2 text-xs tracking-widest"><AlertOctagon size={16} aria-hidden /> INCIDENT LOGS</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-text-muted"><tr>{['TIMESTAMP', 'PERSON ID', 'TYPE', 'CAMERA'].map((h) => <th key={h} className="p-3 font-normal">{h}</th>)}</tr></thead>
            <tbody>
              {state.violations.length === 0 && <tr><td colSpan="4" className="p-8 text-center text-text-muted">{t.noIncidents}</td></tr>}
              {[...state.violations].reverse().map((v) => (
                <tr key={v.id} onClick={() => head.setTime(v.at)} className="cursor-pointer border-t border-gray-800 hover:bg-bg-panel">
                  <td className="p-3"><button className="underline-offset-4 hover:underline">{clock(data, v.at)}</button></td>
                  <td className="p-3 text-white">{unitName(v.person_track_id)}</td>
                  <td className="p-3"><span className="border border-accent-base/30 bg-accent-base/10 px-2 py-1 text-xs">{v.violation_type}</span></td>
                  <td className="p-3 text-text-muted">{v.camera_id}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
