# Dokumentasi Teknis — MineTrack AI
**Versi:** 2.0 · Lokasi file: `docs/dokumentasi_teknis.md` (replace versi 1.x)
**Perubahan v2.0:** Endpoint & skema untuk F4 (PPE), F5 (Cycle Time), F6 (BI Agent). Formula analytics diperluas. Selaras dengan `docs/PRD.md` v2.0 dan `docs/Arsitektur.md` v2.0.

---

## 1. Peta Endpoint API

### Service `api` (FastAPI, Tier 2) — `http://localhost:8000`

| Method | Endpoint | Deskripsi | Modul |
|---|---|---|---|
| POST | `/events` | Ingest batch event dari edge (idempoten) | F1–F5 |
| GET | `/events?unit_id=&type=&from=&to=` | Riwayat event | F1–F3 |
| GET | `/units` | Daftar unit + tipe + status terakhir | F1–F2 |
| GET | `/analytics/utilization?unit_id=&date=` | Utilization %, idle, dwell per zona | F3 |
| GET | `/violations?date=&type=` | Daftar pelanggaran APD + snapshot path | F4 |
| GET | `/violations/summary?date=` | Agregat pelanggaran per jam/tipe | F4 |
| GET | `/cycles?unit_id=&date=` | Daftar cycle per unit | F5 |
| GET | `/cycles/summary?date=` | Rata-rata & anomali cycle per unit | F5 |
| GET | `/snapshots/{filename}` | Serve gambar bukti pelanggaran | F4 |
| GET | `/health` | Health check | — |

### Service `bi-agent` (FastAPI + LangChain, Tier 3) — `http://localhost:8100`

| Method | Endpoint | Deskripsi |
|---|---|---|
| POST | `/ask` | `{ "question": "..." }` → `{ "answer": "...", "sql": "...", "rows_used": n }` |
| GET | `/health` | Health check + status koneksi DB (read-only) |

Field `sql` dikembalikan untuk transparansi demo (bisa ditampilkan collapse di UI) — nilai jual: jawaban agent dapat diaudit.

---

## 2. Kontrak Event (Edge → `POST /events`)

```json
{
  "events": [
    {
      "ts": "2026-07-20T10:05:32.120Z",
      "source": "edge-01",
      "event_type": "phase_started",
      "unit_id": "EXC-02",
      "payload": { "phase": "digging", "confidence": 0.81 }
    }
  ]
}
```

**Tipe event yang valid:**

| event_type | payload wajib | Catatan |
|---|---|---|
| `track_started` / `track_lost` | `unit_type` | Awal/akhir tracking satu unit |
| `zone_entered` / `zone_exited` | `zone_id` | Basis dwell time |
| `ppe_violation` | `violation_type`, `person_track_id`, `snapshot` | `violation_type`: `no_helmet` \| `no_vest` |
| `phase_started` / `phase_ended` | `phase` | `phase`: `digging` \| `swing` \| `dumping` \| `idle` |

**Idempotensi:** kunci unik `(source, ts, event_type, unit_id)`. Kiriman ulang (retry saat sync) di-ignore dengan response 200 + `duplicates: n`. Ini yang membuat pola offline-first → auto-sync aman.

**Buffer edge:** SQLite kecil di container `edge-inference` (`buffer.db`, tabel `outbox`). Flush batch (≤ 200 event) tiap 5 detik saat flag `EDGE_ONLINE=true`; saat `false`, event menumpuk di outbox — dipakai untuk demo "putus sinyal".

---

## 3. Skema Database (SQLite, Tier 2)

```sql
CREATE TABLE events (
  id INTEGER PRIMARY KEY,
  ts TEXT NOT NULL,                 -- ISO 8601 UTC
  source TEXT NOT NULL,
  event_type TEXT NOT NULL,
  unit_id TEXT,
  zone_id TEXT,
  payload_json TEXT,
  UNIQUE(source, ts, event_type, unit_id)
);

CREATE TABLE units (
  unit_id TEXT PRIMARY KEY,         -- "EXC-02", "DT-131"
  unit_type TEXT NOT NULL,          -- excavator|dump_truck|dozer|loader
  label TEXT
);

CREATE TABLE violations (
  id INTEGER PRIMARY KEY,
  ts TEXT NOT NULL,
  person_track_id TEXT NOT NULL,
  violation_type TEXT NOT NULL,     -- no_helmet|no_vest
  snapshot_path TEXT NOT NULL,
  camera_id TEXT DEFAULT 'edge-01'
);

CREATE TABLE phases (
  id INTEGER PRIMARY KEY,
  unit_id TEXT NOT NULL,
  phase TEXT NOT NULL,              -- digging|swing|dumping|idle
  ts_started TEXT NOT NULL,
  ts_ended TEXT,
  duration_s REAL                   -- dihitung dari ts, BUKAN dari frame stream
);

CREATE TABLE cycles (
  id INTEGER PRIMARY KEY,
  unit_id TEXT NOT NULL,
  ts_started TEXT NOT NULL,
  ts_ended TEXT NOT NULL,
  digging_s REAL, swing_s REAL, dumping_s REAL,
  total_s REAL NOT NULL
);
```

`violations`, `phases`, `cycles` adalah **tabel turunan** — diisi worker agregasi di service `api` dari tabel `events`. `events` tetap source of truth; tabel turunan bisa di-rebuild kapan pun (`python -m api.rebuild_aggregates`).

---

## 4. Formula Analytics

### F3 — Utilization *(carry-over v1.x)*
```
active_time(unit)   = Σ durasi unit terdeteksi bergerak / dalam zona kerja
utilization%        = active_time / observed_time × 100
idle_time           = observed_time − active_time
dwell_time(zone)    = Σ (ts zone_exited − ts zone_entered) per zona
```

### F5 — Cycle Time
```
duration(phase)     = ts(phase_ended) − ts(phase_started)      -- dari log
cycle               = urutan lengkap digging → swing → dumping (idle tidak memutus cycle
                      jika < IDLE_GAP_MAX, default 20s)
total_cycle_s       = digging_s + swing_s + dumping_s
avg_cycle(unit,day) = mean(total_cycle_s)
anomali             = total_cycle_s > 1.5 × avg_cycle(unit, hari yang sama)
```
Aturan pembentukan cycle: fase yang tidak lengkap (mis. digging → track_lost) dibuang dari `cycles` tapi tetap ada di `phases` — statistik cycle hanya dari siklus utuh.

### F4 — Violation Cooldown
```
alert baru diterbitkan jika:
  tidak ada violation dengan person_track_id sama
  dan violation_type sama dalam COOLDOWN_S terakhir (default 30s)
```

---

## 5. Konfigurasi

| File | Isi |
|---|---|
| `.env` | `EDGE_ONLINE`, `COOLDOWN_S`, `IDLE_GAP_MAX`, path model ONNX, API keys bi-agent |
| `config/zones.json` | Polygon zona kerja (koordinat piksel per video sampel) |
| `config/phase_rules.yaml` | Ambang heuristik phase classifier (IoU truk, delta centroid, dsb.) |
| `bi-agent/tests/benchmark.yaml` | 50 pertanyaan benchmark numerik & out-of-scope + SQL acuan |

---

## 6. BI Agent — Detail Implementasi

- Koneksi: `sqlite:///.../minetrack.db?mode=ro` (read-only di level koneksi, bukan cuma prompt).
- Whitelist tabel: `events, violations, phases, cycles, units` — tabel lain tidak diekspos ke schema context.
- `LIMIT` baris dipaksa lewat `top_k=50` pada konfigurasi LangChain agent.
- Jika hasil query kosong → jawaban jujur "data tidak tersedia", agent dilarang mengekstrapolasi/mengarang.
- `/ask` mengekstrak SQL **asli** via `return_intermediate_steps` dan mematuhi `ASK_TIMEOUT_S`.

## 7. Testing Minimum per Modul

| Modul | Tes |
|---|---|
| Event ingest | Duplikat event → tidak double insert (idempotensi) |
| Cycle builder | Fixture urutan event → cycle & durasi sesuai ekspektasi; fase tak lengkap dibuang |
| Violation cooldown | Dua violation beruntun < cooldown → 1 record |
| BI agent | Benchmark 50 pertanyaan (44 numerik, 6 out-of-scope). Tes Tingkat-1: SQL ground truth valid. Tingkat-2: Akurasi LLM ≥ 80%. |
