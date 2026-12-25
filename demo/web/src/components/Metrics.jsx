const average = (values) => (values.length ? values.reduce((a, b) => a + b, 0) / values.length : null);

export default function Metrics({ state, t }) {
  const productive = average(state.units.filter((u) => u.unit_type === 'excavator').map((u) => u.utilization));
  const cycle = average(state.cycles.map((c) => c.total_s));
  const slow = state.cycles.filter((c) => c.anomaly).length;
  const items = [
    [t.productive, productive === null ? '—' : `${Math.round(productive)}%`, 'text-ok'],
    [t.cycle, cycle === null ? '—' : `${cycle.toFixed(1)} s`, 'text-ink'],
    [t.slow, slow, slow ? 'text-warn' : 'text-ink'],
    [t.ppe, state.violations.length, state.violations.length ? 'text-crit' : 'text-ink'],
  ];
  return (
    <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {items.map(([label, value, tone]) => (
        <div key={label} className="card">
          <p className="text-sm text-muted">{label}</p>
          <p className={`mt-1 text-3xl font-semibold ${tone}`}>{value}</p>
        </div>
      ))}
    </section>
  );
}
