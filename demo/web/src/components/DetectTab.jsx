import { Loader, UploadCloud } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { detect } from '../detector.js';
import { draw } from '../draw.js';
import Info from './Info.jsx';

export default function DetectTab({ t }) {
  const canvasRef = useRef(null);
  const run = useRef(0); // naik setiap file baru, agar loop video lama berhenti
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => () => { run.current += 1; }, []);

  async function handle(file) {
    if (!file) return;
    const id = (run.current += 1);
    const url = URL.createObjectURL(file);
    setError('');
    setResult(null);
    setBusy(true);
    const show = async (source, width, height) => {
      const { found, ms } = await detect(source, width, height);
      if (id !== run.current) return;
      draw(canvasRef.current, source, width, height, found);
      setResult({ found, ms });
    };
    try {
      if (file.type.startsWith('image/')) {
        const image = new Image();
        image.src = url;
        await image.decode();
        await show(image, image.naturalWidth, image.naturalHeight);
      } else {
        const video = document.createElement('video');
        video.muted = true;
        video.playsInline = true;
        video.src = url;
        await video.play();
        while (id === run.current && !video.ended) {
          await show(video, video.videoWidth, video.videoHeight);
        }
        video.pause();
      }
    } catch {
      if (id === run.current) setError(t.detectFailed);
    }
    URL.revokeObjectURL(url);
    if (id === run.current) setBusy(false);
  }

  const counts = {};
  for (const d of result?.found ?? []) counts[d.label] = (counts[d.label] ?? 0) + 1;

  return (
    <div className="space-y-4">
      <Info t={t} id="detect" />
      <div className="grid gap-6 lg:grid-cols-4">
        <div className="hud-panel space-y-4 p-4 lg:col-span-3">
          <label className="flex cursor-pointer flex-col items-center gap-2 border-2 border-dashed border-accent-mid p-6 text-sm focus-within:border-accent-base"
            onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); handle(e.dataTransfer.files[0]); }}>
            <UploadCloud size={32} aria-hidden />
            {t.pickFile}
            <input type="file" accept="image/*,video/*" className="sr-only"
              onChange={(e) => { handle(e.target.files[0]); e.target.value = ''; }} />
          </label>
          {error && <p className="text-sm text-[#FF3366]">{error}</p>}
          {busy && !result && <p className="flex items-center gap-2 text-sm"><Loader size={16} className="animate-spin" aria-hidden /> {t.loadingModel}</p>}
          <canvas ref={canvasRef} className={`w-full ${result ? '' : 'hidden'}`} />
        </div>
        <div className="hud-panel h-fit p-4">
          <h2 className="mb-3 text-xs tracking-widest text-text-muted">{t.detected}</h2>
          {result && result.found.length === 0 && <p className="text-sm text-text-muted">{t.nothing}</p>}
          <ul className="space-y-1 text-sm">
            {Object.entries(counts).map(([label, n]) => (
              <li key={label} className="flex justify-between border-b border-gray-800 pb-1 uppercase">
                <span>{label.replace('_', ' ')}</span><span className="text-white">{n}</span>
              </li>
            ))}
          </ul>
          {result && <p className="mt-3 text-xs text-text-muted">{result.ms} ms / frame</p>}
          <p className="mt-3 text-xs text-text-muted">{t.modelNote}</p>
        </div>
      </div>
    </div>
  );
}
