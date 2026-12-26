# MineTrack AI 🚜

**Mining Operations Intelligence Platform** — dari computer vision di edge sampai natural language querying untuk mine manager: deteksi & tracking alat berat, monitoring keselamatan (APD), cycle time analytics, dan AI BI Agent — dengan arsitektur offline-first (edge → edge server → cloud).

> ⚠️ Status: MVP portofolio/demo. Arsitektur edge-to-cloud **disimulasikan** via Docker resource limits — bukan deployment hardware fisik. Ini bukan sistem yang sudah dipakai di tambang. Lihat `docs/Arsitektur.md` §7 untuk batasan simulasi.

**Demo web:** https://minetrack-replay.vercel.app (data simulasi)
**Video demo (±2 menit, tanpa suara, dengan teks):** [docs/media/minetrack-demo.mp4](docs/media/minetrack-demo.mp4)

![Deteksi alat berat pada rekaman contoh](docs/media/detection.gif)

![Telemetry, cycle time, dan compliance](docs/media/dashboard.gif)

![Tanya data dalam bahasa natural](docs/media/ask.gif)

<sub>Rekaman contoh: KEmel49, R a mueller, KaiKemmann ([Wikimedia Commons](https://commons.wikimedia.org), CC BY-SA 4.0); kotak dan label ditambahkan oleh model deteksi. GIF deteksi berupa rangkaian tangkapan layar, bukan rekaman kecepatan asli.</sub>

## Fitur (MVP v2.0)
- **F1–F2 · Fleet Tracking** — deteksi orang/truk (YOLO26n) dan alat berat (YOLOv8n dilatih pada ACID) + tracker SORT berbasis centroid buatan sendiri (pengganti ByteTrack, lihat `BUILD_LOG.md`)
- **F3 · Utilization Analytics** — utilization %, idle time, dwell time per zona (event-based)
- **F4 · Smart Safety Monitoring** — deteksi pelanggaran APD (helm, rompi) + alert dengan bukti snapshot
- **F5 · Cycle Time Analytics** — klasifikasi fase ekskavator (digging/swing/dumping) + durasi per siklus dari event log
- **F6 · AI BI Agent** — tanya data operasional dalam bahasa natural ("berapa rata-rata cycle time minggu ini?") → jawaban berbasis SQL yang bisa diaudit

## Satu produk, dua cara menjalankan

| | Web (online) | Lokal (Docker) |
|---|---|---|
| Dashboard | Replay data **simulasi** satu shift | Data hasil pipeline dari videomu |
| Deteksi alat berat | Foto/video diproses di browser, tidak diunggah | Pipeline edge: deteksi, tracking, APD, fase |
| Tanya data | API LLM (Groq atau Gemini) | Gemini, atau LLM lokal lewat Ollama |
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
Untuk LLM lokal, unduh modelnya sekali: `docker compose --profile bi exec ollama ollama pull mistral`.

### Batasan yang diketahui
- Unggah video dari dashboard lokal **tidak berjalan di Docker**: container `api` tidak berisi kode dan model edge. Jalankan lewat service `edge-inference`.
- Jalur LLM lokal (Ollama) di Docker belum diuji.
- Akurasi model deteksi belum diukur.
- Buffer offline di edge disimpan di memori, hilang jika proses mati.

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

## Arsitektur singkat
```mermaid
flowchart LR
  V[Video] --> E[edge-inference<br/>deteksi, tracker, APD, fase]
  E -- event --> A[api<br/>FastAPI + SQLite]
  A --> D[dashboard React]
  A --> B[bi-agent<br/>SQL read-only + SOP]
  B --> L[Gemini atau Ollama]
```

## Tech Stack
YOLO26 · YOLOv8 · SORT · FastAPI · SQLite · LangChain (SQL agent) · React + Tailwind + Recharts · Docker

## Prinsip Desain
1. **Offline-first** — inferensi di edge, buffer lokal, auto-sync saat online
2. **Event-based logging** — semua metrik dihitung dari log, bukan dari stream (tahan lag, auditable)
3. **Model terpisah** — deteksi, PPE, dan klasifikasi fase adalah model independen (mudah maintain & upgrade)

## Lisensi
AGPL-3.0 (lihat `LICENSE`), mengikuti lisensi Ultralytics YOLO yang dipakai untuk melatih model.

---
Dibuat oleh [Muhammad Ariel Shakaramiro](https://www.linkedin.com/in/muhammad-ariel-153b401b2/) — bagian dari portofolio **AI for Mining**.
