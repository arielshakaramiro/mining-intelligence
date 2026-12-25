# Demo replay

Dashboard publik bertema HUD (tab Live Feed, Telemetry, Cycles, Compliance, Omni-Agent) yang memutar
ulang event log satu shift. Data bawaan **simulasi**. Video Live Feed diletakkan di `web/public/videos/`.
Tab Detection menjalankan `web/public/models/excavator.onnx` di browser (onnxruntime-web).

## Jalankan lokal
```bash
cd demo/api && pip install -r requirements.txt uvicorn && uvicorn main:app --port 8000
cd demo/web && npm ci && npm run dev   # http://localhost:5173
```

## Test
```bash
cd demo/api && pytest tests/
cd demo/web && npm test
```

## Deploy ke Vercel
1. Import repo, set **Root Directory** ke `demo`.
2. Isi env `GROQ_API_KEY` dan/atau `GEMINI_API_KEY` (opsional; tanpa keduanya hanya pertanyaan contoh yang aktif). Groq dipakai dulu, Gemini jadi cadangan bila gagal. Model bisa diganti lewat `GROQ_MODEL` dan `BI_AGENT_MODEL`.
3. Pasang kuota di sisi Google: pembatas di API hanya berlaku per instance.

## Memakai data rekaman asli
Ganti `demo/api/replay.db` dengan salinan `data/db/minetrack.db` (tanpa tabel `meta`, label
simulasi hilang otomatis). Jalankan dulu `PRAGMA journal_mode=DELETE;` pada salinannya, dan
periksa bahwa isinya boleh dipublikasikan. Data beberapa klip dengan jeda waktu panjang perlu
disaring per sesi, karena timeline mencakup event pertama sampai terakhir.
