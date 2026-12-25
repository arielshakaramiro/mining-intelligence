// Menghitung kondisi operasi pada detik ke-t dari event log.
// Durasi selalu berasal dari timestamp event, bukan posisi video.

const PRODUCTIVE = new Set(['digging', 'swing', 'dumping']);
const ANOMALY_FACTOR = 1.5;

export function prepare(raw) {
  const times = raw.events.map((e) => Date.parse(e.ts));
  const start = Math.min(...times);
  const rel = (ts) => (Date.parse(ts) - start) / 1000;
  return {
    ...raw,
    start,
    duration: rel(raw.events[raw.events.length - 1].ts),
    events: raw.events.map((e) => ({ ...e, at: rel(e.ts) })),
    violations: raw.violations.map((v) => ({ ...v, at: rel(v.ts) })),
    cycles: raw.cycles.map((c) => ({ ...c, at: rel(c.ts_ended) })),
  };
}

export function stateAt(data, t) {
  const units = new Map(
    data.units.map((u) => [u.unit_id, { ...u, present: false, zone: null, phase: null, since: 0, active: 0, dwell: {}, zoneSince: 0 }]),
  );
  const recent = [];
  const leaveZone = (u, at) => {
    if (u.zone) u.dwell[u.zone] = (u.dwell[u.zone] ?? 0) + at - u.zoneSince;
    u.zone = null;
  };
  for (const e of data.events) {
    if (e.at > t) break;
    recent.push(e);
    const u = units.get(e.unit_id);
    if (!u) continue;
    const excavator = u.unit_type === 'excavator';
    switch (e.event_type) {
      case 'track_started':
        u.present = true;
        if (!excavator) u.since = e.at;
        break;
      case 'track_lost':
        if (u.present && !excavator) u.active += e.at - u.since;
        leaveZone(u, e.at);
        Object.assign(u, { present: false, phase: null });
        break;
      case 'zone_entered':
        leaveZone(u, e.at);
        u.zone = e.zone_id;
        u.zoneSince = e.at;
        break;
      case 'zone_exited':
        leaveZone(u, e.at);
        break;
      case 'phase_started':
        u.phase = e.phase;
        u.since = e.at;
        break;
      case 'phase_ended':
        if (PRODUCTIVE.has(u.phase)) u.active += e.at - u.since;
        u.phase = null;
        break;
      default:
    }
  }

  const list = [...units.values()].map((u) => {
    const running = u.unit_type === 'excavator' ? PRODUCTIVE.has(u.phase) : u.present;
    const active = u.active + (running ? t - u.since : 0);
    const dwell = { ...u.dwell };
    if (u.zone) dwell[u.zone] = (dwell[u.zone] ?? 0) + t - u.zoneSince;
    return {
      ...u,
      dwell,
      running,
      activeSec: Math.round(active),
      utilization: t > 0 ? Math.min(100, Math.round((active / t) * 100)) : 0,
    };
  });

  const done = data.cycles.filter((c) => c.at <= t);
  const totals = {};
  for (const c of done) {
    totals[c.unit_id] ??= { sum: 0, n: 0 };
    totals[c.unit_id].sum += c.total_s;
    totals[c.unit_id].n += 1;
  }
  const cycles = done.map((c) => ({
    ...c,
    anomaly: c.total_s > (ANOMALY_FACTOR * totals[c.unit_id].sum) / totals[c.unit_id].n,
  }));

  return {
    units: list,
    cycles,
    violations: data.violations.filter((v) => v.at <= t),
    recent: recent.slice(-14).reverse(),
  };
}
