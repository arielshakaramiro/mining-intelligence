# Demo replay

Dashboard publik yang memutar ulang event log satu shift. Data bawaan **simulasi**.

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
2. Isi env `GROQ_API_KEY`, `GEMINI_API_KEY`, dan/atau `NVIDIA_API_KEY` (opsional; tanpa key apa pun hanya pertanyaan contoh yang aktif). Urutan pemakaian: Groq, Gemini, lalu DeepSeek lewat NVIDIA NIM. Model bisa diganti lewat `GROQ_MODEL`, `BI_AGENT_MODEL`, dan `NVIDIA_MODEL`. Akses gratis NVIDIA hanya untuk uji coba/evaluasi.
3. Pasang kuota di sisi Google: pembatas di API hanya berlaku per instance.

## Memakai data rekaman asli
Ganti `demo/api/replay.db` dengan salinan `data/db/minetrack.db` (tanpa tabel `meta`, label
simulasi hilang otomatis). Jalankan dulu `PRAGMA journal_mode=DELETE;` pada salinannya, dan
periksa bahwa isinya boleh dipublikasikan. Data beberapa klip dengan jeda waktu panjang perlu
disaring per sesi, karena timeline mencakup event pertama sampai terakhir.
