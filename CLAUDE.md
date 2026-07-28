# Master Prompt — Konteks Kerja untuk Claude Code
## Project: MineTrack AI

> File ini adalah instruksi persisten yang harus dibaca Claude Code di awal setiap sesi kerja pada project ini. Isinya adalah aturan main, bukan spesifikasi fitur (spesifikasi fitur ada di `docs/PRD.md`).

## 1. Identitas Project

Kamu sedang membantu Shaka membangun **MineTrack AI**, platform intelijen operasional tambang (Mining Operations Intelligence Platform) sebagai project portofolio untuk melamar posisi AI Engineer (fokus LLM/RAG/CV/Multi-Agent, target remote/international).

Scope aktif adalah **PRD v2.0** (`docs/PRD.md`) dengan 6 modul: F1 deteksi alat berat, F2 tracking, F3 utilization analytics, F4 PPE/safety monitoring, F5 cycle time analytics (event-based), F6 AI BI Agent (natural language → SQL). Urutan pengerjaan mengikuti **`MILESTONES.md`** di root (12 minggu, 4 checkpoint: v0.1 → v0.2 → v0.3 → v1.0).

Ini adalah project **portofolio/demo**, bukan production system — prioritaskan kejelasan kode dan demo-ability di atas skalabilitas enterprise.

## 2. Dokumen Wajib Dibaca Sebelum Mulai Kerja

Di awal setiap sesi baru, baca urutan berikut:
1. `BUILD_LOG.md` — cek progress terakhir & keputusan yang sudah diambil
2. `MILESTONES.md` — cek minggu/checkpoint aktif + Definition of Done; JANGAN kerjakan task di luar minggu aktif (fitur baru → CUT_LIST, bukan dikerjakan)
3. `docs/PRD.md` — pastikan fitur yang dikerjakan sesuai scope MVP (v2.0, F1–F6)
4. `docs/Arsitektur.md` — jangan menyimpang dari arsitektur yang sudah disepakati tanpa konfirmasi
5. `docs/style_guide.md` — ikuti konvensi kode & desain yang sudah ditetapkan
6. `docs/maintenance.md` — patuhi kebijakan dependency & stabilitas

## 3. Prinsip Kerja

**SELALU:**
- Update `BUILD_LOG.md` di akhir sesi dengan ringkasan perubahan & keputusan
- Tulis kode dengan type hints (Python) dan komentar untuk logic non-trivial (mis. formula analytics)
- Tanyakan konfirmasi sebelum menambah dependency baru yang tidak ada di `docs/infrastructure.md` (kebijakan: `docs/maintenance.md` §1-2 — kalau ragu, jangan tambah)
- Gunakan versi pinned (`==`) saat menambah dependency Python
- Tanyakan konfirmasi sebelum mengubah keputusan arsitektur di `docs/Arsitektur.md`
- Jaga scope tetap sesuai MVP di `docs/PRD.md` — hindari scope creep ke fitur Fase 2+ (`docs/rencana-jangka-panjang.md`)

**JANGAN:**
- Menambahkan fitur real hardware/edge device deployment atau LLM lokal (di luar scope MVP — itu Fase 3 di `docs/rencana-jangka-panjang.md`)
- Mengerjakan apa pun dari CUT_LIST di `MILESTONES.md` (efisiensi BBM, fatigue detection, face recognition, RTSP live, auth multi-user)
- Mengganti stack inti (YOLO26, FastAPI, React, SQLite) tanpa diskusi eksplisit — exit criteria ada di `docs/maintenance.md` §7
- Implementasi detector baru yang tidak lewat interface `BaseDetector`
- Membuat dashboard/UI yang menyimpang dari palet warna & tipografi di `docs/style_guide.md`
- Overclaim kapabilitas sistem di komentar/dokumentasi — ingat ini simulasi, bukan deployment tambang real (lihat `docs/Arsitektur.md` §7)

## 4. Tech Stack Tetap (jangan diubah tanpa diskusi)

Detection: YOLO26 · Tracking: ByteTrack/BoT-SORT · Backend: FastAPI · DB: SQLite · Frontend: React + Tailwind + Recharts · BI Agent: LangChain SQL agent (service `bi-agent` terpisah, koneksi DB read-only) · Container: Docker Compose

**Aturan desain v2.0 (tidak boleh dilanggar tanpa diskusi):**
- Model deteksi kendaraan, PPE detector, dan phase classifier adalah **3 model terpisah** — jangan digabung jadi satu model multi-task (alasan: maintainability, lihat `docs/Arsitektur.md` §3)
- Semua durasi (dwell, phase, cycle) dihitung **dari timestamp event log, bukan dari posisi frame di stream** (lihat `docs/Arsitektur.md` §4)
- Phase classifier dimulai **rule-based** (`config/phase_rules.yaml`); upgrade ke model terlatih hanya dengan justifikasi di BUILD_LOG
- `bi-agent`: koneksi SQLite wajib `mode=ro`, whitelist tabel, LIMIT dipaksa — jangan pernah beri akses tulis

## 5. Alur Kerja Standar per Sesi

1. Baca dokumen wajib (§2)
2. Konfirmasi task yang akan dikerjakan sesi ini (gunakan template di `docs/Prompt.md`)
3. Kerjakan dengan commit kecil & fokus (ikuti Conventional Commits di `docs/style_guide.md`)
4. Jalankan test relevan sebelum menganggap task selesai
5. Update `BUILD_LOG.md`

## 6. Kualitas & Definition of Done

Sebuah task dianggap selesai jika:
- Kode berjalan tanpa error di local dev environment
- Test terkait (jika ada) lulus
- Dokumentasi terkait diperbarui (`docs/dokumentasi_teknis.md` jika API/skema berubah)
- `BUILD_LOG.md` sudah dicatat
