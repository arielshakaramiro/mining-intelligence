# MILESTONES.md — MineTrack AI (MVP v1.0)

> Roadmap 12 minggu, dikalibrasi untuk kapasitas **5–10 jam/minggu**.
> Prinsip utama: **setiap checkpoint harus demoable**. Kalau minggu berjalan meleset, geser — jangan tumpuk.
> Taruh file ini di **root repo**, sejajar dengan `CLAUDE.md` dan `BUILD_LOG.md`.

> **Status 2026-12-27:** tanda centang menunjukkan hasil kerja ada (sebagian berdasarkan BUILD_LOG, tidak semua diuji ulang). Demo per checkpoint (screen recording) digantikan satu video demo rilis.

---

## Aturan Anti-Overscope (baca sebelum mulai tiap minggu)

1. **Satu minggu = satu Definition of Done (DoD).** Kalau DoD tercapai di jam ke-5, berhenti — sisanya buat istirahat atau dokumentasi, bukan fitur baru.
2. **Fitur baru yang muncul di tengah jalan masuk `CUT_LIST` di bawah, bukan ke sprint.** Review cut list hanya di akhir tiap checkpoint.
3. **Model tidak pernah dikejar akurasi di fase MVP.** "Cukup bagus untuk demo video" = selesai. Fine-tuning serius adalah pekerjaan pasca-v1.0.
4. **Jangan ganti teknologi di tengah jalan** (aturan dari `docs/maintenance.md`). YOLO26 works? Lanjut. Sesuai insight webinar: model lama yang works tidak perlu diganti.
5. **Update `BUILD_LOG.md` maksimal 5 menit tiap sesi kerja.** Ini bahan cerita interview, jangan dilewat.

---

## Fase 1 — Core Tracking (Minggu 1–3) → Checkpoint v0.1

### Minggu 1 — Loop inferensi end-to-end
- [ ] Video sampel tambang (2–3 klip) masuk `data/videos/` _(video tidak disimpan di repo)_
- [x] Service `edge-inference` jalan: video → YOLO26 (ONNX) → deteksi bounding box
- [ ] ByteTrack aktif: ID kendaraan persisten antar frame _(diganti tracker SORT centroid, lihat BUILD_LOG)_
- **DoD:** `docker compose up` → log deteksi + track ID muncul di console, tanpa crash selama 1 klip penuh.
- **Jangan:** tuning threshold berlebihan, ganti tracker ke BoT-SORT "buat coba-coba".

### Minggu 2 — Event pipeline & storage
- [x] Refactor output inferensi jadi **event-based logging** (lihat `docs/Arsitektur.md` §5): `track_started`, `zone_entered`, `zone_exited`, `track_lost`
- [x] Event dikirim ke service `api` (FastAPI) → tersimpan di SQLite (skema `events`)
- [x] Definisi zona via file konfigurasi polygon sederhana (`zones.json`)
- **DoD:** Query `GET /events?unit_id=...` mengembalikan riwayat event satu unit dari satu klip.

### Minggu 3 — Analytics dasar + dashboard v0
- [x] Endpoint analytics: utilization %, idle time, dwell time per zona (dihitung dari event, bukan dari stream)
- [x] Dashboard React: 1 halaman — tabel unit aktif + 2 chart (Recharts)
- **DoD / Checkpoint v0.1:** Demo lokal utuh: play video → dashboard menampilkan angka. **Rekam screen recording 1 menit** — ini aset LinkedIn pertama.

---

## Fase 2 — Safety / PPE (Minggu 4–6) → Checkpoint v0.2

### Minggu 4 — Model PPE
- [x] Pilih dataset PPE publik (mis. SH17 / CHV / hard-hat dataset di Roboflow) — **jangan labeling manual di fase ini**
- [x] Latih / pakai pretrained PPE detector (helm, rompi) sebagai **model terpisah** dari detektor kendaraan (prinsip webinar Q8: pisahkan model biar mudah maintain)
- [x] Export ONNX, integrasi lewat abstraksi `BaseDetector` yang sudah ada
- **DoD:** PPE detector jalan di klip berisi pekerja, hasil deteksi masuk log.

### Minggu 5 — Alert pipeline
- [x] Event baru: `ppe_violation` (jenis pelanggaran, timestamp, snapshot frame path)
- [x] Endpoint `GET /violations` + penyimpanan snapshot
- [x] Aturan cooldown (1 pelanggaran per orang per N detik) supaya tidak spam
- **DoD:** Satu klip pelanggaran menghasilkan daftar violation yang masuk akal (tanpa duplikat beruntun).

### Minggu 6 — Safety tab di dashboard
- [x] Tab "Safety": daftar pelanggaran + snapshot + chart pelanggaran per jam
- **DoD / Checkpoint v0.2:** Demo 2 kapabilitas (tracking + safety). Rekam demo ke-2. Update README.

---

## Fase 3 — Cycle Time Analytics (Minggu 7–9) → Checkpoint v0.3

### Minggu 7 — Klasifikasi fase ekskavator (versi pragmatis)
- [x] Mulai dari **heuristik/rule-based** di atas output tracking (dinamika bbox: posisi arm, arah gerak, overlap dengan truk) untuk membedakan `digging / swing / dumping / idle`
- [ ] Kalau heuristik mentok, baru naik ke classifier ringan (frame-level, MobileNet) — **keputusan didokumentasikan di BUILD_LOG**
- **DoD:** Satu klip ekskavator menghasilkan urutan fase yang "masuk akal secara kasat mata" (verifikasi manual, bukan metrik).

### Minggu 8 — Event-based cycle logging
- [x] Event: `phase_started` / `phase_ended` per unit — durasi dihitung **dari log, bukan dari stream** (insight kunci webinar Q8, sebut ini eksplisit di dokumentasi)
- [x] Agregasi: cycle time per siklus, rata-rata per unit per hari
- **DoD:** Output seperti: `Ekskavator #2: digging 26s, swing 8s, dumping 12s — cycle 46s`.

### Minggu 9 — Cycle analytics di dashboard
- [x] Tab "Productivity": tabel cycle per unit, chart tren cycle time, highlight anomali (cycle > 1.5× rata-rata)
- **DoD / Checkpoint v0.3:** Demo 3 kapabilitas. Rekam demo ke-3.

---

## Fase 4 — BI Agent + Rilis (Minggu 10–12) → v1.0

### Minggu 10 — SQL Agent di atas event database
- [x] Service baru `bi-agent` (tier cloud): LangChain SQL agent → SQLite (read-only!)
- [x] Guardrail: whitelist tabel, read-only connection, batas baris hasil
- **DoD:** Pertanyaan natural language ("berapa rata-rata cycle time minggu ini?", "ada berapa pelanggaran APD hari ini?") terjawab benar dari data demo.

### Minggu 11 — Chat UI + konteks dokumen
- [x] Panel chat di dashboard → endpoint `POST /ask`
- [x] (Opsional, hanya jika waktu sisa) RAG kecil atas dokumen SOP dummy untuk menunjukkan hybrid SQL + dokumen
- **DoD:** Demo: manager non-teknis bertanya via chat, jawaban muncul dengan angka dari database.

### Minggu 12 — Polish & rilis
- [x] Deploy demo: API di Railway, dashboard di Vercel (sesuai `docs/deployment.md`) _(Vercel saja, tanpa Railway)_
- [x] README final + arsitektur diagram + pratinjau animasi demo (`docs/readme/`)
- [x] Video demo 2–3 menit (alur cerita: masalah tambang → solusi → demo tiap modul) _(48 detik dengan sound design, lebih pendek dari target; `docs/media/`)_
- [x] Tulisan LinkedIn (bisa seri 3 post: safety, cycle time, BI agent) _(draf di `posting_linkedin.md`, belum diposting)_
- **DoD / v1.0:** Link publik bisa dibuka orang lain tanpa bantuan kamu.

---

## CUT_LIST (ide bagus, TAPI BUKAN SEKARANG)

| Ide | Kenapa ditunda |
|---|---|
| Efisiensi solar/BBM alat berat | Butuh data riil + domain expert (webinar Case 3) — tidak bisa dibuktikan solo |
| Fatigue detection (kamera kabin) | Butuh dataset wajah/kabin, isu privasi, scope beda |
| Face recognition pekerja | Webinar sendiri menyarankan nomor rompi, bukan wajah; kompleksitas etika |
| Fine-tuning YOLO serius di data tambang custom | Pasca v1.0 — MVP cukup pretrained + dataset publik |
| Multi-kamera / RTSP live stream | Simulasi file video cukup untuk portofolio |
| Auth & multi-user dashboard | Demo publik read-only tidak butuh ini |

---

## Ritme Mingguan yang Disarankan (total ±7 jam)

- 2 sesi kerja teknis × 3 jam (weekend / malam)
- 1 sesi 1 jam: update BUILD_LOG, cek milestone, rapikan commit
