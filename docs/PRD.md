# PRD — MineTrack AI
**Versi:** 2.0 · **Status:** Aktif · **Pemilik:** Muhammad Ariel Shakaramiro (Shaka)
**Perubahan v2.0:** Reposisi produk dari "fleet tracking system" menjadi **Mining Operations Intelligence Platform**. Menambahkan modul F4 (Safety/PPE), F5 (Cycle Time Analytics), F6 (AI BI Agent). Lokasi file: `docs/PRD.md` (replace versi 1.x).

---

## 1. Ringkasan Produk

MineTrack AI adalah platform intelijen operasional tambang berbasis computer vision dan LLM, dengan arsitektur offline-first (edge → edge server → cloud). MVP berjalan sebagai **simulasi 3-tier via Docker** menggunakan sampel video — bukan deployment hardware fisik.

**Satu kalimat pitch:** Bukan sekadar detection system — pipeline penuh dari computer vision di edge device sampai natural language querying untuk mine manager non-teknis, dengan arsitektur yang tetap berjalan tanpa internet stabil.

### Masalah yang dijawab (grounding dari riset domain)
- Tambang termasuk 10 industri paling berbahaya; kecelakaan berdampak kerugian USD 1–10 juta + downtime ratusan jam.
- CCTV jarang dimonitor 24/7 oleh manusia; pelanggaran APD dan anomali operasional lolos.
- Produktivitas alat berat (cycle time ekskavator) tidak tercatat otomatis per unit.
- Data operasional tersebar dan tidak bisa ditanya oleh manajemen non-teknis.
- Lokasi tambang remote → solusi harus offline-first, cloud hanya untuk sinkronisasi.

### Target pengguna (persona demo)
| Persona | Kebutuhan |
|---|---|
| HSE Officer | Bukti pelanggaran APD real-time + rekap harian |
| Site Supervisor | Utilization & cycle time per unit, deteksi anomali produktivitas |
| Mine Manager (non-teknis) | Bertanya dalam bahasa natural, dapat jawaban berbasis data |

### Tujuan proyek (meta)
Portofolio utama untuk lamaran AI Engineer — membuktikan irisan skill CV + backend + LLM/RAG dalam satu sistem koheren, bukan tiga proyek terpisah.

---

## 2. Scope

### In-scope (MVP v1.0)
- F1–F3: deteksi, tracking, analytics utilization (scope v1.x, dipertahankan)
- F4: PPE/safety compliance detection + alert
- F5: Cycle time analytics ekskavator (event-based)
- F6: AI BI Agent (natural language → SQL atas event database)

### Out-of-scope (lihat juga `MILESTONES.md` → CUT_LIST)
- Efisiensi BBM/solar (butuh domain expert + data riil — webinar Case 3)
- Fatigue detection kamera kabin, face recognition (privasi; webinar menyarankan ID rompi)
- Live RTSP multi-kamera, autentikasi multi-user, deployment hardware fisik
- Fine-tuning model pada data tambang proprietary

---

## 3. Fitur & Requirement

### F1 — Deteksi Alat Berat *(carry-over v1.x)*
YOLO26 (ONNX Runtime) mendeteksi kelas: dump truck, excavator, dozer, wheel loader, person.
**AC:** deteksi konsisten pada sampel video demo; FPS tercatat di log.

### F2 — Multi-Object Tracking *(carry-over v1.x)*
ByteTrack memberikan ID persisten per unit sepanjang klip.
**AC:** ID tidak berganti pada oklusi ringan; ID switch dicatat sebagai known limitation.

### F3 — Utilization Analytics *(carry-over v1.x)*
Utilization %, idle time, dwell time per zona — dihitung dari event log.
**AC:** angka di dashboard konsisten dengan event di database (dapat diaudit via API).

### F4 — Smart Safety Monitoring (PPE) *(baru)*
**Deskripsi:** Model PPE terpisah mendeteksi helm & rompi pada person; pelanggaran menghasilkan event + snapshot frame.
**Keputusan desain:** model PPE **dipisah** dari detektor kendaraan (mudah maintain — prinsip webinar Q8). Identifikasi individu tidak memakai wajah; jika diperlukan, gunakan nomor rompi (saran domain dari webinar).
**User story:** Sebagai HSE Officer, saya melihat daftar pelanggaran APD dengan bukti snapshot dan waktu kejadian, agar bisa menindaklanjuti tanpa menonton CCTV manual.
**AC:**
1. Event `ppe_violation` tersimpan dengan jenis pelanggaran, timestamp, path snapshot.
2. Cooldown mencegah duplikasi alert beruntun untuk orang yang sama.
3. Dashboard tab Safety menampilkan daftar + chart pelanggaran per jam.

### F5 — Cycle Time Analytics *(baru — differentiator utama)*
**Deskripsi:** Mengklasifikasikan fase aktivitas ekskavator (digging / swing / dumping / idle) dan mencatatnya sebagai event berpasangan `phase_started`/`phase_ended`. Durasi dihitung **dari log, bukan dari stream** — menghindari distorsi lag stream (insight webinar Q8).
**Pendekatan bertahap:** rule-based di atas dinamika tracking dulu; upgrade ke classifier ringan hanya jika heuristik gagal (keputusan dicatat di `BUILD_LOG.md`).
**User story:** Sebagai Site Supervisor, saya melihat cycle time per unit per hari untuk menemukan unit yang underperform.
**AC:**
1. Output per siklus: durasi tiap fase + total cycle (contoh: digging 26s, swing 8s, dumping 12s → 46s).
2. Agregasi harian per unit + deteksi anomali sederhana (cycle > 1.5× rata-rata unit).
3. Fase salah klasifikasi diperlakukan sebagai known limitation, didokumentasikan dengan contoh.

### F6 — AI Business Intelligence Agent *(baru — "wow" layer)*
**Deskripsi:** Chat interface di dashboard; LangChain SQL agent menerjemahkan pertanyaan natural language menjadi query read-only atas database event, lalu menjawab dengan angka.
**Contoh pertanyaan yang harus terjawab:**
- "Berapa rata-rata cycle time ekskavator minggu ini?"
- "Ada berapa pelanggaran APD hari ini, dan jam berapa paling sering?"
- "Unit mana yang idle paling lama kemarin?"
**Guardrail (wajib):** koneksi database read-only; whitelist tabel; limit baris; jawaban selalu menyertakan angka sumber, tanpa fabrikasi — jika data tidak ada, agent menjawab "data tidak tersedia".
**AC:**
1. ≥ 8 dari 10 pertanyaan benchmark internal terjawab benar pada data demo.
2. Pertanyaan di luar cakupan ditolak dengan sopan, bukan dijawab ngarang.
3. Latency jawaban < 15 detik pada demo.

---

## 4. Metrik Keberhasilan (portofolio, bukan produksi)

| Metrik | Target |
|---|---|
| Demo publik hidup (Railway + Vercel) | Bisa diakses tanpa bantuan pemilik |
| Video demo | 2–3 menit, mencakup 3 modul |
| Checkpoint demoable | v0.1 / v0.2 / v0.3 / v1.0 masing-masing ada rekaman |
| Cerita interview | Tiap modul punya ≥ 1 keputusan teknis terdokumentasi di BUILD_LOG |

## 5. Risiko

| Risiko | Mitigasi |
|---|---|
| Klasifikasi fase ekskavator lebih sulit dari perkiraan | Fallback rule-based; scope minimal 3 fase; anggap "reasonable by eye" cukup untuk MVP |
| Dataset PPE publik kualitas rendah | Terima sebagai limitation; pilih klip demo yang representatif |
| SQL agent halusinasi | Guardrail read-only + benchmark 10 pertanyaan + jawaban wajib sertakan angka sumber |
| Overscope | `MILESTONES.md` adalah kontrak; fitur baru → CUT_LIST |

## 6. Referensi
- `docs/Arsitektur.md` v2.0 — desain sistem & trade-off
- `MILESTONES.md` — roadmap 12 minggu
- Materi webinar "Implementasi AI di Mining" — sumber prinsip offline-first, event-based logging, pemisahan model
