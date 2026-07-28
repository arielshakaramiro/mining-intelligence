# Arsitektur — MineTrack AI
**Versi:** 2.0 · Lokasi file: `docs/Arsitektur.md` (replace versi 1.x)
**Perubahan v2.0:** Menambahkan model PPE (F4), pipeline klasifikasi fase (F5), service `bi-agent` (F6), skema event diperluas, dan trade-off desain terkait.

---

## 1. Gambaran 3-Tier (Simulasi Docker)

```
┌─────────────────────────────────────────────────────────────────┐
│ TIER 1 — EDGE DEVICE (service: edge-inference, resource-limited)│
│  video sample → YOLO26 (ONNX) ──┐                               │
│                                 ├→ ByteTrack → track state      │
│  PPE detector (ONNX, terpisah) ─┘        │                      │
│  Phase classifier (rule-based /  ────────┤                      │
│  classifier ringan)                      ▼                      │
│                              EVENT EMITTER (event-based logging)│
│                              buffer lokal → sync saat "online"  │
└──────────────────────────────────┬──────────────────────────────┘
                                   │ HTTP (simulasi link tak stabil)
┌──────────────────────────────────▼──────────────────────────────┐
│ TIER 2 — EDGE SERVER (service: api — FastAPI + SQLite)          │
│  /events ingest → validasi → SQLite                             │
│  agregasi analytics (utilization, cycle, violations)            │
│  penyimpanan snapshot pelanggaran                               │
└──────────────────────────────────┬──────────────────────────────┘
                                   │
┌──────────────────────────────────▼──────────────────────────────┐
│ TIER 3 — CLOUD (services: dashboard, bi-agent)                  │
│  dashboard (React+Tailwind+Recharts): Fleet | Safety |          │
│    Productivity | Ask AI                                        │
│  bi-agent (FastAPI + LangChain SQL agent, read-only ke SQLite)  │
└─────────────────────────────────────────────────────────────────┘
```

Prinsip offline-first (pola #1 webinar): semua inferensi terjadi di Tier 1; Tier 3 hanya konsumsi data + reasoning. Simulasi "putus sinyal" dilakukan dengan menahan sync buffer edge (flag konfigurasi), lalu auto-sync saat flag online — ini fitur demo yang layak ditunjukkan.

---

## 2. Komposisi Service (Docker Compose)

| Service | Teknologi | Tier | Catatan v2.0 |
|---|---|---|---|
| `edge-inference` | Python, ONNX Runtime, ByteTrack | 1 | +PPE detector, +phase classifier, +event buffer |
| `api` | FastAPI + SQLite | 2 | +tabel & endpoint baru (violations, phases) |
| `dashboard` | React + Tailwind + Recharts | 3 | +tab Safety, Productivity, Ask AI |
| `bi-agent` *(baru)* | FastAPI + LangChain | 3 | SQL agent read-only; LLM via API (bukan bagian klaim offline) |

Keputusan: `bi-agent` dipisah dari `api` agar (a) dependensi LangChain tidak mencemari service inti, (b) bisa mati tanpa mengganggu ingest, (c) jujur secara arsitektur — reasoning layer memang tier cloud.

---

## 3. Model Layer — Kenapa Tiga Model Terpisah

Mengikuti rekomendasi eksplisit webinar (Q8): **pisahkan model deteksi dan klasifikasi** demi kemudahan develop & maintain.

| Model | Tugas | Bentuk |
|---|---|---|
| Vehicle detector | dump truck, excavator, dozer, loader, person | YOLO26 → ONNX, via `BaseDetector` |
| PPE detector | helm, rompi (pada crop person) | model terpisah → ONNX, via `BaseDetector` |
| Phase classifier | digging / swing / dumping / idle | v1: rule-based atas dinamika bbox; v2 (jika perlu): classifier ringan |

Semua lewat abstraksi `BaseDetector` yang sudah ada — mengganti model = mengganti implementasi, pipeline tidak berubah.

**Rule-based phase classifier (v1) — sinyal yang dipakai:**
- IoU/overlap bbox ekskavator ↔ bbox truk (indikasi dumping)
- Perubahan centroid & aspect ratio bbox antar frame (indikasi swing)
- Stabilitas posisi + durasi (indikasi digging vs idle)
Ambang di `config/phase_rules.yaml` agar bisa dituning tanpa sentuh kode.

---

## 4. Skema Data (SQLite)

```sql
-- inti (v1.x, dipertahankan)
events(id, ts, unit_id, event_type, zone_id, payload_json)

-- v2.0 baru
violations(id, ts, person_track_id, violation_type, snapshot_path, camera_id)
phases(id, unit_id, phase, ts_started, ts_ended, duration_s)   -- duration dihitung dari log
cycles(id, unit_id, ts_started, ts_ended, digging_s, swing_s, dumping_s, total_s)
units(unit_id, unit_type, label)
```

`phases` diisi dari pasangan event `phase_started`/`phase_ended`; `cycles` adalah agregasi satu putaran penuh. **Durasi selalu dihitung dari timestamp log, bukan dari posisi frame di stream** — keputusan ini dicantumkan di dokumentasi karena merupakan praktik yang benar untuk video analytics (lag stream tidak mempengaruhi metrik).

---

## 5. Kontrak Event (Edge → API)

```json
{
  "ts": "2026-07-20T10:05:32.120Z",
  "source": "edge-01",
  "event_type": "phase_started",       // track_started|zone_entered|zone_exited|
                                       // ppe_violation|phase_started|phase_ended|track_lost
  "unit_id": "EXC-02",
  "payload": { "phase": "digging", "confidence": 0.81 }
}
```

- Edge menyimpan event ke buffer lokal (SQLite kecil di container edge) → flush batch ke `POST /events` saat "online".
- Idempotensi: `(source, ts, event_type, unit_id)` unik — sync ulang tidak menduplikasi data.

---

## 6. BI Agent (F6) — Desain & Guardrail

```
user question → /ask → LangChain SQL agent
  ├─ schema context: hanya tabel whitelist (events, violations, phases, cycles, units)
  ├─ koneksi SQLite READ-ONLY (mode=ro)
  ├─ LIMIT dipaksa pada hasil
  └─ jawaban = angka hasil query + kalimat ringkas; tanpa data → "data tidak tersedia"
```

- Benchmark internal 10 pertanyaan (disimpan di `bi-agent/tests/benchmark.yaml`); target ≥ 8 benar.
- **Offline-First via Local LLM:** Awalnya BI Agent menggunakan Gemini Cloud API. Sebagai bagian dari Fase 3, sistem mendukung *fallback/override* menggunakan **Ollama (Llama-3 8B / Mistral)** yang berjalan di lokal *container*. Ini menggaransi 100% *data privacy* dari operasi tambang yang tidak pernah keluar dari jaringan *on-premise*.

### Kalkulasi Kebutuhan Hardware untuk Local LLM (Fase 3 Sizing)
Skenario untuk menjalankan *Mistral 7B / Llama-3 8B* terkuantisasi (Q4_K_M) pada *on-premise server* di area tambang:
*   **VRAM / RAM:** Model Q4 butuh ~4.5 GB - 5 GB untuk memuat bobot (weights), ditambah *context window* (8k tokens) untuk riwayat percakapan dan skema DB, sehingga butuh *buffer* total ~8 GB RAM.
*   **Kecepatan (Token/s):**
    *   Jika tanpa GPU (CPU Only, misal Intel Xeon), performa berada di kisaran ~5-8 *tokens per second* (t/s). Sangat bisa digunakan jika sistem *batch processing* asinkron (misalnya laporan malam harian), tapi terasa lambat untuk UI Chat *real-time*.
    *   Jika memakai GPU entry-level (RTX 3060 / 4060 12GB VRAM), VRAM 12GB bisa sepenuhnya memuat model Q4 ke VRAM (full offload), menghasilkan >40 t/s. Sangat cepat dan responsif untuk percakapan *real-time*.
*   **Justifikasi Bisnis:** Pengadaan GPU 12GB lokal sangat terjangkau dibanding langganan bulanan Cloud LLM + satelit internet konstan. Keamanan data (tidak bocor ke pihak ketiga) adalah argumen terkuatnya.

---

## 7. Batasan Simulasi (jujur di dokumentasi)

1. "Edge device" = container dengan CPU/memori dibatasi, bukan Jetson/mini PC fisik.
2. Input = file video sampel, bukan RTSP live.
3. Putus-sambung jaringan disimulasikan flag, bukan kondisi jaringan riil.
4. Akurasi model dibatasi dataset publik — angka demo bukan klaim production.
5. Ollama berjalan di satu mesin dengan API, mensimulasikan server *on-premise* tambang (bukan berjalan di edge-node kamera yang sama).

## 8. Trade-off Utama (bahan cerita interview)

| Keputusan | Alternatif ditolak | Alasan |
|---|---|---|
| 3 model terpisah | 1 model multi-task | Maintainability; ganti/upgrade satu model tanpa retrain semuanya |
| Event-based logging | Timing dari stream | Tahan lag; metrik dapat diaudit dari database |
| Rule-based phase dulu | Langsung deep learning | Hemat waktu MVP; upgrade path jelas; keputusan berbasis cost-benefit |
| SQLite (dengan WAL Mode) | PostgreSQL / SQLAlchemy | Untuk Edge Server (Tier 2), instalasi PostgreSQL memberatkan proses *deployment* di remote area. SQLite yang dioptimasi dengan Write-Ahead Logging (WAL) dapat menghandle *concurrency* puluhan stream tanpa overhead sysadmin (Zero-Config). |
| bi-agent service terpisah | Gabung ke api | Isolasi dependensi + kejujuran arsitektur tier |
