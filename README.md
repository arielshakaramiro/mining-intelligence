# MineTrack AI 🚜

**Mining Operations Intelligence Platform** — dari computer vision di edge sampai natural language querying untuk mine manager: deteksi & tracking alat berat, monitoring keselamatan (APD), cycle time analytics, dan AI BI Agent — dengan arsitektur offline-first (edge → edge server → cloud).

> ⚠️ Status: MVP portofolio/demo. Arsitektur edge-to-cloud **disimulasikan** via Docker resource limits — bukan deployment hardware fisik. BI Agent memakai LLM via API (roadmap: LLM lokal). Lihat `docs/Arsitektur.md` §7 untuk batasan simulasi.

**Demo web:** https://minetrack-replay.vercel.app (data simulasi)

## Fitur (MVP v2.0)
- **F1–F2 · Fleet Tracking** — deteksi alat berat (YOLO26) + multi-object tracking (ByteTrack) dengan ID persisten
- **F3 · Utilization Analytics** — utilization %, idle time, dwell time per zona (event-based)
- **F4 · Smart Safety Monitoring** — deteksi pelanggaran APD (helm, rompi) + alert dengan bukti snapshot
- **F5 · Cycle Time Analytics** — klasifikasi fase ekskavator (digging/swing/dumping) + durasi per siklus dari event log
- **F6 · AI BI Agent** — tanya data operasional dalam bahasa natural ("berapa rata-rata cycle time minggu ini?") → jawaban berbasis SQL yang bisa diaudit

## Satu produk, dua cara menjalankan

| | Web (online) | Lokal (Docker) |
|---|---|---|
| Dashboard | Replay data **simulasi** satu shift | Data hasil pipeline dari videomu |
| Deteksi alat berat | Foto/video diproses di browser, tidak diunggah | Pipeline edge: deteksi, tracking, APD, fase |
| Tanya data | API LLM (Groq atau Gemini) | LLM lokal lewat Ollama |
| Kode | [`demo/`](demo/README.md) | `services/` |

Model di web (`demo/web/public/models/excavator.onnx`) dilatih pada Alberta Construction Image
Dataset (ACID), 10 kelas alat berat. Belum ada angka akurasi yang dipublikasikan untuk model ini. Uji cepat 7 foto publik (2026-12-26): 5 terdeteksi benar, 1 dump truck terlewat, 1 bulldozer terbaca sebagai wheel loader — bukan pengukuran akurasi.

## Menjalankan lokal
```bash
cp .env.example .env
docker compose up --build              # dashboard http://localhost:3000, API http://localhost:8000/docs
docker compose --profile bi up --build # tambah BI agent (http://localhost:8100/docs)
```
Bobot model pipeline lokal dan video tidak disertakan di repo; taruh di `models/` dan `data/videos/`.

## Dokumentasi
| File | Isi |
|---|---|
| `CLAUDE.md` | Konteks kerja untuk Claude Code |
| `MILESTONES.md` | Roadmap 12 minggu + Definition of Done per minggu |
| `BUILD_LOG.md` | Log progress & keputusan |
| `docs/PRD.md` | Product requirements (v2.0, F1–F6) |
| `docs/Arsitektur.md` | Desain sistem, skema event, trade-off |
| `docs/dokumentasi_teknis.md` | API, skema data, formula analytics |
| `docs/rencana-jangka-panjang.md` | Roadmap pasca-MVP (Fase 2–5) |

## Tech Stack
YOLO26 · ByteTrack · FastAPI · SQLite · LangChain (SQL agent) · React + Tailwind + Recharts · Docker

## Prinsip Desain
1. **Offline-first** — inferensi di edge, buffer lokal, auto-sync saat online
2. **Event-based logging** — semua metrik dihitung dari log, bukan dari stream (tahan lag, auditable)
3. **Model terpisah** — deteksi, PPE, dan klasifikasi fase adalah model independen (mudah maintain & upgrade)

## Lisensi
AGPL-3.0 (lihat `LICENSE`), mengikuti lisensi Ultralytics YOLO yang dipakai untuk melatih model.

---
Dibuat oleh [Muhammad Ariel Shakaramiro](https://www.linkedin.com/in/muhammad-ariel-153b401b2/) — bagian dari portofolio **AI for Mining**.
