import { useCallback, useEffect, useState } from 'react';
import { prepare } from './replay.js';

const START_AT_S = 8 * 60; // mulai di tengah shift agar layar pertama tidak kosong
const TICK_MS = 250;

export function useReplayData() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const load = useCallback(() => {
    setError(false);
    fetch('/api/replay')
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((raw) => setData(prepare(raw)))
      .catch(() => setError(true));
  }, []);
  useEffect(load, [load]);
  return { data, error, reload: load };
}

export function usePlayhead(duration) {
  const [time, setTime] = useState(START_AT_S);
  const [speed, setSpeed] = useState(10);
  const [playing, setPlaying] = useState(
    () => !window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  );
  useEffect(() => {
    if (!playing || !duration) return undefined;
    const id = setInterval(() => {
      setTime((t) => (t >= duration ? 0 : Math.min(duration, t + (speed * TICK_MS) / 1000)));
    }, TICK_MS);
    return () => clearInterval(id);
  }, [playing, speed, duration]);
  return { time: Math.min(time, duration || time), setTime, speed, setSpeed, playing, setPlaying };
}
