# Rencana Jangka Panjang — MineTrack AI
**Versi:** 2.0 · Lokasi file: `docs/rencana-jangka-panjang.md` (replace versi 1.x)
**Perubahan v2.0:** Fase 1 didefinisikan ulang mengikuti scope PRD v2.0 (F1–F6, 12 minggu via `MILESTONES.md`). Fase 2–5 disusun ulang sebagai jalur pendalaman pasca-v1.0, diprioritaskan berdasarkan nilai untuk karier AI Engineer, bukan kelengkapan produk.

> Prinsip: fase pasca-MVP itu **opsional dan dipilih sesuai kebutuhan lamaran kerja saat itu** — bukan kewajiban berurutan. Satu fase yang selesai tuntas lebih bernilai daripada tiga fase setengah jadi.

---

## Fase 1 — MVP v1.0 (Minggu 1–12) ✅ = kontrak aktif

Scope, milestone mingguan, dan checkpoint sepenuhnya diatur di `MILESTONES.md`. Ringkas:

| Checkpoint | Isi | Aset yang dihasilkan |
|---|---|---|
| v0.1 (M3) | Deteksi + tracking + utilization dashboard | Demo video #1 |
| v0.2 (M6) | PPE detection + alert + Safety tab | Demo video #2 |
| v0.3 (M9) | Cycle time analytics + Productivity tab | Demo video #3 |
| v1.0 (M12) | BI Agent + deploy publik (Railway + Vercel) | Link live, video 2–3 mnt, seri post LinkedIn |

**Definisi selesai Fase 1:** link publik jalan tanpa bantuan pemilik + README dengan diagram arsitektur + BUILD_LOG berisi keputusan teknis tiap modul. Setelah ini tercapai, **mulai apply kerja** — jangan menunda lamaran demi Fase 2.

---

## Fase 2 — Kedalaman Model (estimasi 4–6 minggu, pasca-v1.0)

Pilih **maksimal dua** dari daftar ini, sesuai lowongan yang sedang dikejar:

1. **Fine-tuning YOLO26 pada data tambang** — kurasi dataset (AIDCON + footage berlisensi bebas), training run terdokumentasi, before/after mAP di README. *(Selaras insight webinar Q5: fine-tuning model pada domain spesifik lebih bernilai daripada ganti model besar.)*
2. **Phase classifier v2** — upgrade dari rule-based ke classifier ringan (frame-level), dengan perbandingan kuantitatif vs heuristik. Cerita interview: "saya tahu kapan deep learning layak dipakai."
3. **Evaluasi sistematis** — pakai skill `llm-evaluation` untuk BI agent: perluas benchmark 10 → 50 pertanyaan, tambahkan regression test di CI.

**Sinyal untuk memilih fase ini:** lowongan yang dikejar menekankan "model training / CV engineer".

## Fase 3 — Offline-First Sungguhan (estimasi 4–6 minggu)

1. **LLM lokal untuk BI Agent** — ganti API cloud dengan model open-source terkuantisasi (pola webinar Case 6). Dokumentasikan sizing memakai metode simulasi batch processing (webinar Q4) — ini talking point yang sangat jarang dimiliki kandidat junior.
2. **RTSP live stream** — ganti input file video dengan simulasi RTSP (mediamtx), buffer & reconnect nyata.
3. **Deploy edge fisik (opsional, butuh dana)** — Raspberry Pi / mini PC bekas sebagai Tier 1 nyata; ubah klaim "simulasi" menjadi "tested on real edge hardware".

**Sinyal:** lowongan edge AI / IoT / perusahaan tambang & industri.

## Fase 4 — Skala & Produksi (estimasi 4–6 minggu)

1. Migrasi SQLite → PostgreSQL + alasan terdokumentasi (single-writer limit).
2. Observability: Prometheus + Grafana untuk FPS, latency ingest, error rate (skill `model-deployment`).
3. Multi-kamera: dua stream paralel + agregasi lintas kamera.
4. CI/CD penuh: build image, test, deploy otomatis (skill `devops-cicd`).

**Sinyal:** lowongan MLOps / platform engineer / backend-heavy AI.

## Fase 5 — Ekspansi Domain (hanya jika ada permintaan nyata)

- Fatigue detection, anomaly detection CCTV umum, fire & smoke detection — semua dari cut list MVP.
- Efisiensi BBM/solar: **tetap terkunci** sampai ada akses domain expert + data riil (webinar Case 3). Jangan dibuka hanya karena menarik.

---

## Kriteria Ganti Teknologi (rujuk `docs/maintenance.md`)

Teknologi hanya diganti jika: (a) blocker fungsional yang tidak bisa di-workaround, (b) dependency ditinggalkan/unmaintained, atau (c) kebutuhan fitur baru yang terbukti tidak mungkin di stack sekarang. "Ada yang lebih baru" bukan alasan — konsisten dengan insight webinar Q5.

## Kalibrasi Ulang

Review dokumen ini setiap selesai satu fase, atau saat mulai proses lamaran serius. Pertanyaan kuncinya selalu sama: **fase mana yang paling menaikkan peluang untuk lowongan yang sedang saya kejar sekarang?**
