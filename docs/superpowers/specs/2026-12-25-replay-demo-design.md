# Demo replay MineTrack di Vercel

## Tujuan
Link publik yang bisa langsung dicoba reviewer tanpa Docker, model, atau upload video.

## Cakupan
- Dashboard baru yang memutar ulang event log: timeline, kondisi unit, utilisasi, siklus, pelanggaran APD.
- Tanya-data: pertanyaan bahasa natural -> SQL read-only -> jawaban beserta SQL-nya.
- Tidak termasuk: upload video, factory reset, deteksi live. Pipeline lama di `services/` tidak diubah.

## Pendekatan
- A (dipilih): React + FastAPI dalam satu project Vercel, SQLite read-only ikut di-deploy.
- B: dashboard di Vercel, API dan agent di Railway. Dua layanan yang harus dijaga.
- C: statis penuh + satu fungsi tanya-data. Backend hampir tidak terlihat.

## Keputusan
- LangChain di demo diganti pemanggilan REST Gemini langsung (ukuran fungsi serverless). `bi-agent` lama tetap ada.
- SOP disertakan utuh di prompt (dokumennya pendek), tanpa FAISS.
- Tanpa `GEMINI_API_KEY`, tersedia pertanyaan contoh dengan SQL tetap.
- Data awal SIMULASI (`tools/build_replay_db.py`, seed tetap). Data rekaman asli menggantikan `demo/api/replay.db` dengan skema yang sama.
- Warna mengikuti `docs/style_guide.md`.

## Guardrail SQL
Koneksi `mode=ro`, authorizer hanya mengizinkan SELECT pada tabel whitelist, satu statement, batas waktu, maksimal 50 baris.
