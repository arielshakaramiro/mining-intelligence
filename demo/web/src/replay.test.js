import { test } from 'node:test';
import assert from 'node:assert/strict';
import { prepare, stateAt } from './replay.js';

const at = (s) => new Date(Date.UTC(2026, 0, 1, 0, 0, s)).toISOString();
const ev = (s, event_type, unit_id, extra = {}) => ({ ts: at(s), event_type, unit_id, zone_id: null, phase: null, ...extra });
const cycle = (id, end, total_s) => ({ id, unit_id: 'excavator-1', ts_started: at(end - total_s), ts_ended: at(end), total_s });

const data = prepare({
  units: [{ unit_id: 'excavator-1', unit_type: 'excavator' }, { unit_id: 'dump_truck-1', unit_type: 'dump_truck' }],
  events: [
    ev(0, 'track_started', 'excavator-1'),
    ev(0, 'phase_started', 'excavator-1', { phase: 'digging' }),
    ev(30, 'phase_ended', 'excavator-1', { phase: 'digging' }),
    ev(30, 'phase_started', 'excavator-1', { phase: 'idle' }),
    ev(40, 'track_started', 'dump_truck-1'),
    ev(41, 'zone_entered', 'dump_truck-1', { zone_id: 'LOADING_ZONE_01' }),
    ev(60, 'zone_exited', 'dump_truck-1', { zone_id: 'LOADING_ZONE_01' }),
    ev(70, 'track_lost', 'dump_truck-1'),
    ev(100, 'phase_ended', 'excavator-1', { phase: 'idle' }),
  ],
  violations: [{ id: 1, ts: at(50), person_track_id: 'person-1', violation_type: 'no_vest' }],
  cycles: [cycle(1, 20, 10), cycle(2, 40, 10), cycle(3, 90, 40)],
});

const unit = (state, id) => state.units.find((u) => u.unit_id === id);

test('state only reflects events up to the playhead', () => {
  const s = stateAt(data, 50);
  assert.equal(unit(s, 'excavator-1').phase, 'idle');
  assert.equal(unit(s, 'dump_truck-1').zone, 'LOADING_ZONE_01');
  assert.equal(s.cycles.length, 2);
  assert.equal(s.violations.length, 1);
  assert.equal(stateAt(data, 49).violations.length, 0);
});

test('excavator utilisation counts productive phases only', () => {
  assert.equal(unit(stateAt(data, 60), 'excavator-1').utilization, 50);
});

test('truck utilisation counts tracked time and ends on track_lost', () => {
  const truck = unit(stateAt(data, 100), 'dump_truck-1');
  assert.equal(truck.present, false);
  assert.equal(truck.utilization, 30);
});

test('a cycle over 1.5x the unit average is flagged', () => {
  assert.deepEqual(stateAt(data, 100).cycles.filter((c) => c.anomaly).map((c) => c.id), [3]);
});

test('active seconds and dwell time per zone come from event timestamps', () => {
  const at = (s) => new Date(Date.UTC(2026, 0, 1, 0, 0, s)).toISOString();
  const ev = (s, event_type, zone_id = null) => ({ ts: at(s), unit_id: 'dump_truck-1', event_type, zone_id });
  const data = prepare({
    units: [{ unit_id: 'dump_truck-1', unit_type: 'dump_truck' }],
    violations: [],
    cycles: [],
    events: [ev(0, 'track_started'), ev(10, 'zone_entered', 'A'), ev(25, 'zone_exited'), ev(30, 'zone_entered', 'A'), ev(60, 'track_lost')],
  });
  const [open] = stateAt(data, 40).units;
  assert.deepEqual(open.dwell, { A: 25 });
  assert.equal(open.activeSec, 40);
  assert.deepEqual(stateAt(data, 60).units[0].dwell, { A: 45 });
});
