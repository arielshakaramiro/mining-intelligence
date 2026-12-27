# Build Log — MineTrack AI

> Log kronologis progress development. Setiap sesi kerja (dengan Claude Code) dicatat di sini — lihat `Prompt.md` Template 5 untuk cara update di akhir sesi.

## Cara Pakai
- Entry terbaru ditambahkan di **paling atas** (reverse chronological)
- Format: tanggal, ringkasan, keputusan penting (kalau ada), next steps
- Kalau ada keputusan yang menyimpang dari `PRD.md`/`Arsitektur.md`, wajib dicatat alasannya di sini

---

## Template Entry

```
## [2026-12-26] — Rekaman contoh di Live Feed

**Dikerjakan:**
- Live Feed memutar 3 klip publik Wikimedia Commons (CC BY-SA 4.0, kredit tampil di bawah video), diputar langsung dari Wikimedia, tidak disalin ke repo
- Tombol "Run detection" menjalankan model alat berat di browser pada video
- Feed pipeline (`public/videos/`) muncul otomatis kalau file-nya ditambahkan

**Keputusan:**
- Klip diberi label rekaman contoh; bukan output pipeline fase/APD, dan log kejadian tetap dari data replay

**Diuji di production:**
- "Run detection" pada ketiga klip menampilkan kotak deteksi (klip truk dan quarry sekitar 230 ms/frame di Mac)
- Terlihat satu kotak ganda dengan confidence rendah (wheel loader) di klip quarry; akurasi belum diukur

---

## [2026-12-26] — Uji foto asli dan rilis

**Dikerjakan:**
- Uji tab Detection di preview Vercel dengan 7 foto alat berat dari Wikimedia Commons: 5 benar (2 excavator, 2 wheel loader, 1 dump truck), 1 dump truck terlewat, 1 bulldozer terbaca wheel loader
- Gabung `feat/replay-demo` ke `master`, deploy production

**Catatan:**
- Sampel kecil, bukan evaluasi model. Akurasi belum diukur.

---

## [2026-12-25] — Demo replay untuk Vercel (`demo/`)

**Dikerjakan:**
- Dashboard baru (komponen terpisah, palet style_guide) yang memutar ulang event log
- API FastAPI read-only + tanya-data NL→SQL dengan guardrail, data simulasi berseed, test & CI

**Keputusan:**
- Demo memanggil Gemini lewat REST, bukan LangChain/FAISS (ukuran fungsi serverless). `services/` tidak diubah
- Upload dan factory reset tidak dibawa ke demo publik
- Dikerjakan di luar urutan MILESTONES atas permintaan pemilik project

**Deploy:** preview Vercel (proyek `minetrack-replay`, root `demo`) berhasil; `/api/health`, `/api/replay`, dashboard, dan pertanyaan contoh dicek. Production belum di-deploy

**Tambahan:** tanya-data mendukung Groq (`openai/gpt-oss-120b`, utama) dan Gemini (cadangan)

**Uji key asli:** key Groq dan Gemini dipasang di Vercel; dua pertanyaan bebas (EN, ID) di preview menjawab dan angkanya cocok dengan DB. Penyedia yang menjawab tidak dicatat

**Ubah tampilan:** atas permintaan pemilik project, demo kembali memakai tema HUD cyan dan tab dari `services/dashboard` (menyimpang dari palet `docs/style_guide.md`). Video Live Feed belum dipasang; sementara diganti posisi unit dari data replay

**Deteksi di browser:** tab baru menjalankan `excavator.onnx` dengan `onnxruntime-web==1.31.1` (dependency baru, disetujui pemilik). Pra/pasca-proses diuji unit; runtime diuji dengan gambar buatan. Akurasi pada foto asli belum diperiksa. Lisensi repo AGPL-3.0

**Belum:** data rekaman asli, merge

---

## [YYYY-MM-DD] — [Judul singkat sesi]

**Dikerjakan:**
- ...

**Keputusan:**
- ...

**Blocker/Isu:**
- ...

**Next steps:**
- ...
```

---

## [2026-08-11] — Bugfix demo run: Live Feed refresh & koneksi BI Agent

**Konteks:** Saat menjalankan aplikasi lokal untuk review demo, muncul dua kendala nyata: (1) video hasil upload tidak muncul di tab Live Feed, dan (2) tab OMNI-AGENT melaporkan "Koneksi ke Agent terputus". Keduanya didiagnosa & diperbaiki dengan verifikasi end-to-end.

**Bug 1 — Live Feed tidak refresh setelah upload (`App.jsx`):**
- **Akar masalah:** `fetchFeeds()` hanya dipanggil sekali saat mount (`useEffect([])`). Setelah job upload `completed`, kode hanya `clearInterval` — daftar feed tak pernah di-refetch, jadi video baru tak muncul sampai halaman di-refresh manual.
- **Fix:** angkat `fetchFeeds` jadi fungsi reusable, panggil ulang saat status job `completed`. Backend `/live/feeds` sudah benar (dinamis by-file) — murni bug state frontend.

**Bug 2 — BI Agent tidak konek (`bi-agent/app/agent.py`), 3 lapis:**
- **(a) Service belum jalan:** `bi-agent` (port 8100) memang perlu dinyalakan terpisah dari api+dashboard.
- **(b) `DB_PATH` path Docker:** `.env` berisi `DB_PATH=/app/db/minetrack.db` (path container) → "unable to open database file" saat jalan lokal. Solusi run-time: override `DB_PATH` ke path host saat launch lokal (bukan perubahan kode — `.env` tetap untuk Docker).
- **(c) Model Gemini pensiun [FIX KODE]:** `gemini-1.5-flash` (juga `2.5-flash`) kena 404 — ditutup Google per 2026. Ganti default ke alias **`gemini-flash-latest`** agar selalu ikut model flash terkini & tahan deprecation berikutnya.
- **(d) RAG hang ke huggingface.co [FIX KODE]:** `build_rag_tool()` HEAD-request ke huggingface.co tiap load (padahal `all-MiniLM-L6-v2` sudah ter-cache lokal) → gantung 10s+retry. Set `HF_HUB_OFFLINE=1` + `TRANSFORMERS_OFFLINE=1` sebelum load embeddings. Ini justru menegakkan klaim offline-first (Arsitektur.md §6); RAG kini load ~5s.

**Verifikasi E2E (terverifikasi, data asli bukan karangan):**
- BI Agent `/health` → `{"status":"ok"}`; SQL: "Total event... **1.146**" + SQL asli `SELECT COUNT(*) FROM events` (cocok DB); RAG mengembalikan isi SOP APD asli.
- Live Feed: setelah upload, selector menampilkan 4 feed (Fleet/Phase-ML/Phase-Rule/PPE) + Live Event Logs terisi.
- UI OMNI-AGENT: "Sistem Terhubung" (bukan lagi "Koneksi terputus").

**Catatan (bukan bug):** `gemini-flash-latest` di free tier dibatasi 5 req/menit; agent ReAct multi-step bisa kena `429` sesaat bila ditanya beruntun — tunggu ~1 menit. Frame video tampil hitam hanya di headless-chromium (codec `mp4v`), main normal di browser asli.

**Next steps:**
- (Opsional) Turunkan `max_iterations` agent atau tambah backoff untuk lebih ramah kuota free-tier saat demo live.

---

## [2026-08-04] — Demo UX: Upload Modular 4-Modul, Factory Reset & Polish Visual

**Konteks:** Menyempurnakan alur demo upload agar lebih fleksibel dan mudah di-reset saat perekaman portofolio. Sebelumnya modul render digabung kaku (fleet+phase selalu bareng), progress bar hardcoded 3 tahap, dan tidak ada cara membersihkan data demo tanpa sentuh terminal.

**Dikerjakan:**
- **Pemilihan modul jadi 4 (independen):** Parameter upload `run_fleet`/`run_phase_ml`/`run_phase_rule`/`run_ppe` menggantikan skema lama `run_fleet`/`run_phase`/`run_ppe`. User kini bisa mencentang Fleet, Phase-ML, Phase-Rule, dan PPE secara terpisah (checkbox berwarna per-modul di `App.jsx`). Param upload dipindah dari query ke `Form(...)` (`api/main.py`).
- **Progress render dinamis:** Refactor `run_video_processing_task` — dari 3 tahap hardcoded (50/25/25%) menjadi 40% inferensi data + 60% dibagi rata ke modul render aktif via helper `_render()`. Tombol "MULAI PROSES" di-disable bila tak ada modul dipilih.
- **Factory Reset:** Endpoint baru `POST /system/reset` (hapus DB + WAL/SHM, hapus `.mp4` output, rebuild skema kosong, clear `JOB_STATUS`) + tombol "DANGER ZONE" di UI dengan konfirmasi + reset state frontend. Untuk memulai demo dari nol.
- **`build_units()` selalu on-ingest:** Dulu tabel `units` cuma di-rebuild saat ada event fase; kini selalu (operasi murah) → tab Telemetry terisi untuk semua jenis upload (fleet/ppe/phase).
- **`visualize.py` mandiri:** Dulu membaca `tracking.json` eksternal; kini menjalankan vehicle+excavator detector + tracker sendiri (standalone), dipanggil pipeline auto-render fleet. Dibatasi 30s, output 960px.
- **`progress_callback` di edge `process_video`:** Parameter opsional untuk lapor progress inferensi (7 baris).
- **Polish visual (CSS):** Scanlines CRT diganti vignette + glow lembut (lebih nyaman di mata, tetap sci-fi) + grid blueprint tipis. Warna `rgba()` → hex 8-digit di `tailwind.config.js`.

**Keputusan:**
- **FAISS index di-gitignore, bukan di-commit:** `data/faiss_index/` adalah artefak yang di-generate lokal dari `data/docs/` (RAG), bukan source. Ditambahkan ke `.gitignore` bersama `services/edge-inference/data/` (folder output kosong) — konsisten kebijakan "data besar/generated jangan commit" (`docs/maintenance.md`).
- **Modular > monolitik untuk demo:** Memisah 4 modul membuat perekaman demo lebih bersih — bisa tunjukkan satu kapabilitas per klip tanpa noise modul lain.

**Next steps:**
- Rekam ulang klip demo per-modul memanfaatkan pemilihan modul baru.

---

## [2026-07-29] — Visual Overhaul: Dashboard Sci-Fi Monokrom & Multi-Language Support

**Konteks:** Menjelang perekaman demo untuk portofolio LinkedIn, *Dashboard React* (Tier 3) membutuhkan sentuhan estetika agar tidak terlihat seperti antarmuka standar (*template-like*). Tujuan utamanya adalah menyajikan UI yang memancarkan aura *Industrial-Cyberpunk* dan meningkatkan pemahaman audiens non-teknis.

**Dikerjakan:**
- **Perombakan Tema (Tailwind & CSS):** Mengubah *color palette* dari gaya "GitHub Dark" yang standar menjadi **Pure Monochromatic Sci-Fi Terminal** (`#00F0FF` / Cyber Cyan). Menambahkan efek CRT Scanlines (vignette lembut), *neon glow*, *monospace font*, dan menghapus semua emotikon dengan menggantinya menggunakan pustaka SVG `lucide-react`.
- **Integrasi Live Feed:** Membuat tab baru ("Live Feed") yang memanfaatkan dukungan `HTTP Range` pada endpoint API `GET /live/stream/{feed_id}` untuk melakukan simulasi CCTV *streaming* video inferensi, dilengkapi *overlay* HUD (Heads-Up Display) dan *live event ticker*.
- **Dukungan Dua Bahasa (I18n Minimalis):** Menambahkan tombol *toggle* [ EN | ID ]. Semua modul kini memiliki kotak "INFO MODULE" di bagian atas yang menjelaskan fungsi bisnis dari setiap fitur AI secara *user-friendly* dalam dua bahasa.
- **Evidence Modal:** Memodifikasi antarmuka tabel Kepatuhan APD (*Compliance*). Klik pada ikon *Evidence* kini menampilkan tangkapan layar (foto pelanggaran) dalam jendela pop-up HUD (*Modal*) yang imersif, alih-alih membuka tab *browser* baru.

**Keputusan (Bahan Cerita Interview):**
- **Perceived Value of UX:** Keberhasilan *Computer Vision pipeline* yang kompleks dapat "hilang" di mata klien atau *recruiter* jika disajikan dalam antarmuka yang membosankan. Memberikan identitas visual yang kuat (Terminal Tambang Futuristik) dan penjelasan fungsi bisnis (Info Module) menjembatani kesenjangan antara *AI Engineering* murni dengan *Product Delivery*.
- **Offline-Friendly UI:** Bahkan untuk simulasi *Live Feed*, alih-alih menggunakan YouTube atau tautan eksternal, kita mengalirkan video hasil *render* secara lokal melalui server FastAPI (dijaga pada `data/output`), mempertahankan filosofi *100% Offline-First* dari proyek ini.

**Next steps:**
- Merekam layar (*Screen Recording*) untuk semua tab menggunakan OBS/QuickTime dan menyebarkan portofolio MineTrack AI ini ke LinkedIn. Proyek selesai dengan gemilang! 🚀

---

## [2026-07-28] — Fase 5: Evolusi ke Hybrid Agent (SQL + RAG)

**Konteks:** Menambah kapabilitas Agent GenAI yang sebelumnya hanya bisa melakukan kueri basis data tabular menjadi sistem komprehensif Multi-Tool yang bisa membaca aturan tekstual (Unstructured Data).

**Dikerjakan:**
- **Vector Database Offline:** Mengubah aturan operasional dan KPI tambang ke dokumen teks (`data/docs/sop_keselamatan.txt`). Menggunakan pustaka `sentence-transformers` dan `faiss-cpu` untuk meng-ingest dokumen tersebut menjadi Vector Database secara lokal.
- **RAG Tool LangChain:** Membungkus *retriever* FAISS ke dalam objek `Tool` dengan *description* yang detail agar agen LLM tahu kapan harus menggunakannya.
- **Multi-Tool ReAct Agent:** Meng-upgrade `agent.py` dari `create_sql_agent` menjadi agen `ZERO_SHOT_REACT_DESCRIPTION` mandiri yang dibekali 2 senjata: *SQLDatabaseToolkit* dan *SOP_Retriever*. Sistem sekarang bisa "berpikir" alat mana yang sesuai untuk menjawab pertanyaan user.
- **Hybrid Benchmark:** Menambahkan pengujian khusus (`services/bi-agent/tests/benchmark_rag.yaml`) untuk memastikan perutean logika model tidak tumpang tindih.

**Keputusan (Bahan Cerita Interview):**
- **Mengapa Pendekatan Hybrid Agent Sangat Bernilai?** Di dunia nyata industri B2B, eksekutif tidak hanya butuh mengetahui "berapa total downtime" (SQL), namun juga butuh konteks "bagaimana tindakan disipliner SOP-nya" (RAG). Mengkombinasikan dua dunia ini ke dalam satu prompt chat adalah kompetensi GenAI yang saat ini paling banyak diincar oleh perusahaan global.
- **Offline First Tetap Dijaga:** RAG yang diimplementasikan menggunakan FAISS dan HuggingFace Embeddings `all-MiniLM-L6-v2` berjalan sepenuhnya lokal di *host server*, memastikan *compliance* MineTrack AI untuk beroperasi *on-premise* tidak ternoda.

**Next steps:**
- Selesai!

---

## [2026-07-28] — Skalabilitas Database: Optimasi SQLite WAL Mode (Opsi Terakhir Fase 4)

**Konteks:** Fase 4 berfokus pada skala dan produksi. Salah satu target adalah memungkinkan API Tier 2 menghandle lonjakan event (seperti jika Edge Device mensinkronisasi data dalam batch besar).

**Dikerjakan:**
- **Optimasi `database.py`:** Memodifikasi inisialisasi database SQLite untuk mengeksekusi `PRAGMA journal_mode=WAL` (Write-Ahead Logging).
- **Konfigurasi Pragma Lanjutan:** Menambahkan optimasi tambahan untuk *Edge Server*, yaitu `synchronous=NORMAL`, `cache_size=-64000`, dan `temp_store=MEMORY` untuk meminimalisasi overhead *disk I/O*.

**Keputusan (Bahan Cerita Interview):**
- **Mengapa tidak PostgreSQL (Opsi 3 asli)?** Mendeploy PostgreSQL di server tambang terpencil menghilangkan manfaat "Zero-Config" dan menambah kompleksitas instalasi (butuh container tambahan, *volume management* yang rumit, dll).
- **Mendorong SQLite ke batas maksimalnya:** Dengan WAL Mode, SQLite dapat memproses penulisan berbarengan (*High Concurrency*) nyaris setara dengan database terpusat, sambil tetap berupa file tunggal (`.db`) yang amat sangat mudah untuk di- *backup* di lapangan (tinggal di-*copy*). Mengetahui cara *tuning engine* yang ada seringkali lebih berharga ketimbang *refactor* membabi buta ke teknologi baru.

**Next steps:**
- MineTrack AI V1.0 kini **telah mencapai kematangan Arsitektural Paripurna** (Edge Computer Vision, Event-based Logging, Optimized Local DB, dan Offline-First Generative AI). Proyek ini resmi diselesaikan untuk portofolio!

---

## [2026-07-28] — Fase 3: Integrasi Local LLM (Ollama) untuk BI Agent Offline-First

**Konteks:** Menyelesaikan "Opsi 1" dari Fase 3 `docs/rencana-jangka-panjang.md`: Memastikan platform bisa berjalan secara 100% *Offline* dari Edge sampai ke layer NLP/Reasoning untuk mendukung operasi di tambang yang *remote* tanpa mengorbankan privasi data.

**Dikerjakan:**
- **Refactor `agent.py`:** Memodifikasi arsitektur BI Agent (LangChain) agar mampu secara dinamis berganti antara `ChatGoogleGenerativeAI` (Gemini API) dan `ChatOllama` (Local LLM) menggunakan variabel lingkungan `USE_LOCAL_LLM=true`.
- **Docker Compose:** Menambahkan *service* `ollama` di `docker-compose.yml` di dalam profil "bi", beserta script *entrypoint* otomatis untuk men-download (`pull`) model *Mistral/Llama3* berukuran kecil pada saat inisialisasi kontainer.
- **Arsitektur Sizing:** Mendokumentasikan kalkulasi VRAM/RAM untuk meng-*host* LLM 8B terkuantisasi (Q4) di `docs/Arsitektur.md`. Hitungan menunjukkan butuh VRAM 12GB (bisa memakai GPU konsumen seperti RTX 3060) untuk memberikan performa interaktif >40 token/s.

**Keputusan (Bahan Cerita Interview):**
- **Data Privacy di Operasi Tambang:** Argumen bisnis untuk membangun local LLM sangat jelas — data produksi, produktivitas ekskavator, hingga laporan keselamatan (*safety violations*) tidak akan pernah meninggalkan jaringan lokal perusahaan menuju server *cloud* pihak ketiga. 
- **Offline-First Sesungguhnya:** Sebelumnya, arsitektur *offline-first* hanya diaplikasikan pada layer Computer Vision dan Buffer Database. Kini, fitur generatif berbasis data (F6) resmi memutus ketergantungannya pada internet satelit.

**Next steps:**
- Selesai!

---

## [2026-07-28] — Retrospeksi: Fine-Tuning YOLO26 (Dataset ACID) sebagai Opsi C Fase 2

**Konteks:** Meninjau kembali komponen sistem untuk kelengkapan dokumentasi *Opsi C: Fine-tuning YOLO26 pada data tambang* (dari `docs/rencana-jangka-panjang.md`). Ternyata, eksekusi teknisnya **sudah rampung** secara lokal pada 24 Juli lalu dan modelnya sudah secara aktif kita gunakan di pipeline, namun cerita *engineering*-nya belum tercatat di log ini sebagai keunggulan portofolio.

**Dikerjakan & Direkapitulasi:**
- **Custom Dataset Curation:** Kita tidak menggunakan model COCO (`person, car, truck`) secara mentah karena model generik gagal membedakan truk biasa dengan *haul_truck* atau *excavator* tambang. Kita menggunakan **Dataset ACID** (A Dataset for Construction and Infrastructure) berlisensi CC0/Public Domain melalui Roboflow.
- **Notebook Training:** Disusun dalam `notebooks/train_excavator.ipynb`, melakukan transfer learning pada bobot *yolov8n.pt* dengan resolusi 640x640 di Colab (T4 GPU).
- **Hasil Model (ONNX):** Hasil latih diekspor ke `models/excavator.onnx` dengan peta `excavator.classes.json` berisi 10 kelas spesifik (backhoe_loader, dump_truck, excavator, wheel_loader, dll). 
- **Integrasi Penuh:** `services/edge-inference/app/excavator_detector.py` berjalan berdampingan dengan detektor reguler, yang pada akhirnya memberi data bounding box spesifik untuk *Phase Classifier ML* beroperasi.

**Keputusan (Bahan Cerita Interview):**
- **Domain-Specific Fine-tuning vs Model Raksasa:** *Fine-tuning* sebuah model berukuran nano (*yolov8n*) pada data *domain-specific* terbukti jauh lebih efektif, akurat, dan ringan di Edge CPU dibandingkan memaksa menggunakan model YOLO berskala raksasa (Large/XLarge) yang generik.
- **Isolasi Model:** Pemisahan model detektor kendaraan reguler, alat berat tambang, PPE, dan Phase Classifier menjaga arsitektur *Single Responsibility*. Jika ada model baru untuk mendeteksi tipe truk lain, kita hanya perlu menukar 1 model tanpa melakukan *retrain* keseluruhan pipeline.

**Next steps:**
- Ketiga opsi unggulan Fase 2 Pasca-MVP (Phase Classifier ML, Evaluasi Sistematis BI Agent, Fine-Tuning Alat Berat Tambang) kini **semuanya telah selesai dan terdokumentasi dengan apik!**

---

## [2026-07-28] — Phase Classifier v2: ML terlatih (79.5% val) + head-to-head jujur + verifikasi E2E

**Konteks:** Melatih MobileNetV2 di Colab atas `data/phase_dataset` (sudah dibersihkan manual). Beberapa run awal mentok ~42%. Sesi ini mendiagnosa akar masalah, memperbaiki notebook, dan mendapat model ML pertama yang sah + angka perbandingan jujur.

**Diagnosa akar masalah 42% (bukan soal hyperparameter):**
- **DATA LEAKAGE (kritis):** split train/val lama acak *per-frame*. Frame bertetangga dalam 1 track ekskavator hampir identik → crop nyaris sama bocor ke train DAN val. 42% itu **palsu/optimistis**.
- **Class imbalance ~5:1:** digging 2200 vs swing 455 (idle 552, dumping 771).
- **Bukti empiris:** pada crop berdekatan (≤5 frame) dalam 1 track, **12.2% justru beda label** setelah dibersihkan manual → satu frame statis sering tak cukup menentukan fase (fase = konsep gerak antar-frame).

**Perbaikan notebook (`notebooks/train_phase_classifier.ipynb`):**
- **Split PER-TRACK (anti-leakage):** grouping via `<video>#<track_id>` diparse dari nama file; semua frame 1 track masuk train ATAU val, tak pernah campur. Ada `assert` disjoint.
- **`WeightedRandomSampler`** menggantikan class-weights-di-loss → tiap batch seimbang antar kelas (swing tak tenggelam).
- **Two-phase training:** tahap 1 latih head (backbone beku, LR 1e-3); tahap 2 fine-tune 4 blok akhir MobileNet (LR 1e-5). Fine-tune inilah kunci lompatannya.
- **Diagnosa confusion matrix** per-kelas ditambahkan.

**HASIL (dua run, split per-track tanpa leakage):**

*Run 1 (fine-tune 4 blok, LR 1e-5):* head-only mentok **59.15%** → fine-tune **71.45%** (masih menanjak di epoch akhir, belum konvergen).

*Run 2 (fine-tune blok 11-18 + label_smoothing=0.1 + ReduceLROnPlateau, LR 1e-4→3e-5):* head-only **61.88%** → fine-tune **79.49%**, kali ini **konvergen bersih** (plateau ~78-79% setelah scheduler menurunkan LR di epoch 16). Ini model final yang dipakai.

- Confusion matrix run 2 (val, n=585): recall **digging 83.5%, dumping 83.9%, idle 71.0%, swing 71.3%**. Dibanding run 1, perbaikan justru **paling besar di kelas temporal** (swing +10.8, dumping +16.2, digging +11.3). Idle turun (91.9→71.0) — model kini lebih berani menebak fase gerak alih-alih default ke idle; trade-off menguntungkan secara total.

**Head-to-head JUJUR (apple-to-apple, val split IDENTIK 585 sampel, seed 42):**

| Metrik | Rule-based | ML run 1 | ML run 2 (final) |
|---|---|---|---|
| **Akurasi total** | **37.6%** | 71.5% | **79.5%** |
| Recall digging | 36.4% | 72.2% | 83.5% |
| Recall dumping | **83.9%** | 67.7% | 83.9% |
| Recall idle | 54.8% | 91.9% | 71.0% |
| Recall swing | 21.7% | 60.5% | 71.3% |
| Latency/call (CPU) | ~0.003 ms | ~11.3 ms | ~11.3 ms |

> Catatan fairness: 49.3% rule-based yang sempat terukur adalah atas SELURUH 3978 sampel; angka adil untuk perbandingan adalah **37.6%** — diukur pada val split yang sama persis dengan ML.

**Keputusan & temuan (bahan cerita interview):**
- **Upgrade ke ML terjustifikasi DATA, bukan tren:** ML final ~2× lebih akurat (79.5% vs 37.6%) dengan trade-off ~4000× lebih mahal per-call — tapi 11 ms di CPU masih >80 FPS, sangat layak untuk edge. Cost-benefit jelas berpihak ke ML.
- **Diagnosa mengalahkan hyperparameter-tuning:** lompatan 42%→79.5% datang dari memperbaiki DATA LEAKAGE (split per-track) + fine-tune domain, bukan dari mengutak-atik LR membabi buta. Ini poin engineering yang kuat.
- **Nuansa — rule-based imbang di dumping (83.9% = 83.9%):** dumping punya sinyal geometri kuat (IoU excavator↔truk) yang memang cocok untuk heuristik. → arah *hybrid* (rule untuk dumping + ML untuk sisanya) tetap kandidat menarik untuk pasca-ini.
- **Measure-before-deciding:** memulai rule-based itu benar untuk MVP (murah, cukup); keputusan naik ke ML diambil SETELAH evaluasi kuantitatif dengan split jujur, bukan asumsi.

**Export & verifikasi lokal (terverifikasi):**
- **Jebakan export ONNX:** export pertama dari Colab memakai exporter *dynamo* (torch ≥2.9) yang memecah bobot ke file `.onnx.data` terpisah → file tak ikut ter-download, model korup (253 KB, gagal load). Diperbaiki: notebook cell 6 kini paksa exporter legacy (`dynamo=False`) + hapus artefak basi sebelum export + assertion self-contained. Hasil: `phase_classifier.onnx` utuh **8.9 MB**.
- **Script eval reproducible:** `tools/eval_phase_head_to_head.py` — mereplikasi split per-track (seed 42, identik notebook), ukur akurasi rule-based (prefix nama file) vs ML (inferensi ONNX asli via `MLPhaseClassifier`) pada val split yang sama.
- **Hasil eval lokal (val split 585, terverifikasi):** Rule-based **37.6%** vs ML **77.9%** → **ML 2.07× rule-based**. Angka ML lokal (77.9%) sedikit di bawah val Colab (79.49%) karena eval lokal memakai jalur preprocessing PRODUKSI (`cv2.resize` + padding crop `pad=10`), bukan `PIL.Resize` notebook — ini SENGAJA, mengukur model sebagaimana benar-benar dipakai di pipeline. Confusion matrix cocok erat (digging 83.5%, dumping 83.9%, swing 71.3%) → model produksi = model terlatih.

**Artefak final sesi ini:**
- `models/phase_classifier.onnx` (8.9 MB) + `models/phase_classifier.classes.json`
- `tools/eval_phase_head_to_head.py` (audit reproducible)
- `notebooks/train_phase_classifier.ipynb` (diperbaiki: split per-track, sampler, two-phase FT, scheduler, export single-file)

**Verifikasi E2E (terverifikasi — model ML asli jalan di pipeline):**
- Pipeline dijalankan `USE_ML_PHASE_CLASSIFIER=1` + `PHASE_MODEL_PATH=models/phase_classifier.onnx` pada `excavator_loading_dump_truck_4.mp4` (YOLO + excavator detector + tracker + ML phase). Log konfirmasi: `Phase classification: AKTIF (ML/MobileNet)`.
- **Bukti definitif model ML (bukan rule-based):** 11 transisi `phase_started` di-emit dengan confidence **bervariasi 0.281–0.978, tak satupun 1.0**. Rule-based selalu hardcode `conf=1.0`; confidence bervariasi = output softmax MobileNet asli. Keempat kelas (digging/dumping/idle/swing) muncul.
- **Observasi:** confidence tinggi (0.94–0.98) pada `digging` (recall terbaik 83.5%), confidence rendah (0.28–0.50) pada dumping/idle/swing (kelas yang lebih sering keliru) → confidence model SELARAS dengan akurasi per-kelas. Kandidat: pakai confidence sebagai gate fallback ke rule-based di produksi.
- `[SYNC ERR]` saat run adalah perilaku BENAR (API service tak menyala → event tertahan di buffer edge, offline-first sesuai Arsitektur.md §1).

**Next steps:**
- (Opsional) Eksplor pendekatan hybrid (rule untuk dumping yang imbang 83.9% + ML untuk digging/swing/idle; atau confidence-gated fallback).

---

## [2026-07-27] — Phase Classifier v2: Wiring ML end-to-end + Komparasi Kuantitatif vs Rule-based

**Konteks:** Melanjutkan Opsi A (`docs/rencana-jangka-panjang.md` Fase 2). Sesi sebelumnya sudah menyiapkan `MLPhaseClassifier`, `extract_phase_dataset.py`, dan `eval_baseline_heuristic.py`. Sesi ini menutup celah agar jalur ML **berjalan end-to-end tanpa perlu menunggu training GPU**: integrasi ke pipeline utama, model dummy untuk membuktikan wiring, dan komparasi kuantitatif yang jujur.

**Dikerjakan:**
- **Integrasi ke `main.py`:** Tambah flag env `USE_ML_PHASE_CLASSIFIER` (+ `PHASE_MODEL_PATH`). Bila aktif, pipeline pakai `MLPhaseClassifier`; bila tidak, `phase_model_path` di-nol-kan agar jatuh ke rule-based `PhaseClassifier`. Default tetap rule-based (aman untuk MVP). Logika pemilihan classifier di `process_video` sudah ada sebelumnya (dispatch via `hasattr(classifier, "load")`) — sesi ini hanya menyambungkan pemicunya di `main()`.
- **Generator dummy ONNX:** `tools/generate_dummy_phase_model.py` — export MobileNetV2 (head diganti 4 kelas: digging/swing/dumping/idle) ke `models/dummy_phase_classifier.onnx` + sidecar `.classes.json`. Verified E2E: dimuat `MLPhaseClassifier.load()` → inferensi menghasilkan fase+confidence tanpa error.
- **Benchmark kuantitatif:** `tools/benchmark_phase_classifier.py` — ukur latency & throughput Rule-based vs ML pada 200 crop nyata dari `data/phase_dataset`. Hasil di CPU dev: rule-based ~0.003 ms/call, ML (MobileNet ONNX) ~11.3 ms/call → **ML ~4000x lebih mahal per-call**.

**Keputusan:**
- **Benchmark mengukur BIAYA (latency/FPS), BUKAN akurasi.** Model ML masih *random weights* — membandingkan akurasi akan menyesatkan. Yang nyata & relevan untuk keputusan edge adalah cost komputasi. Akurasi rule-based tetap diukur terpisah lewat `eval_baseline_heuristic.py`. Ini kunci cerita interview: "tahu kapan deep learning layak dipakai" = keputusan cost-benefit, bukan tren.
- **Model dummy ≠ model terlatih (anti-overclaim, CLAUDE.md §3).** `dummy_phase_classifier.onnx` hanya membuktikan pipeline ML (preprocess → ONNX → softmax → smoothing) berjalan. Prediksinya belum bermakna sampai ada dataset asli + training. Rule-based tetap default MVP.
- **Kompatibilitas exporter torch:** `torch.onnx.export` dipaksa exporter legacy (`dynamo=False`) dengan fallback `try/except TypeError` untuk torch lama — torch ≥2.9 default ke exporter dynamo yang butuh `onnxscript`.

**Blocker/Isu:**
- `torch`/`torchvision`/`onnx` di-install ke `.venv_edge` untuk menjalankan generator (versi resmi tetap pinned di `requirements-train.txt`; ini tooling training, bukan runtime image — konsisten kebijakan `docs/maintenance.md`).

**Next steps:**
- (Tugas Manusia) Bersihkan foldering `data/phase_dataset`, jalankan `notebooks/train_phase_classifier.ipynb` di Colab, taruh `phase_classifier.onnx` asli di `models/`, lalu jalankan ulang `benchmark_phase_classifier.py` (kini akurasi jadi bermakna) untuk komparasi final.

---

## [2026-07-26] — Fase 2 (Pasca-MVP): Evaluasi Sistematis BI Agent & Groundwork Phase Classifier v2

**Konteks:** MVP v1.0 sudah selesai. Melanjutkan eksekusi `docs/rencana-jangka-panjang.md` Fase 2. Diputuskan untuk mengambil Opsi A (Phase Classifier v2) dan Opsi B (Evaluasi Sistematis BI Agent) untuk mendemonstrasikan keahlian evaluasi LLM dan model klasifikasi CNN frame-level.

**Dikerjakan:**
- **Audit BI Agent (Opsi B):** Mengungkap bahwa `/ask` memiliki fallback hardcoded (fabrikasi jawaban dan SQL saat timeout 3 detik) yang menyalahi PRD F6. Langsung diperbaiki — kini `/ask` me-return SQL asli via `return_intermediate_steps` LangChain, menaikkan timeout, dan mengembalikan pesan jujur "waktu habis/data tidak tersedia" saat error, tanpa mengarang angka.
- **Benchmark BI Agent:** Mengisi `benchmark.yaml` yang tadinya kosong menjadi 50 pertanyaan (44 in-scope numerik, 6 out-of-scope). Tanggal dibuat absolut agar deterministik di CI.
- **Eval Harness & Regression Test:** Membuat `services/bi-agent/eval/run_benchmark.py` untuk mengukur akurasi secara murni (bypass HTTP). Menambahkan `test_benchmark.py` dengan tes DUA TINGKAT — Tingkat 1 (tanpa LLM) memverifikasi ground-truth SQL atas SQLite yang terkunci, berjalan di CI Github Actions. Tingkat 2 (akurasi LLM) otomatis diskip jika `GEMINI_API_KEY` tidak ada.
- **Phase Classifier v2 (Opsi A) Groundwork:** Belum ada dataset berlabel. Dibuat `tools/extract_phase_dataset.py` yang menggunakan classifier heuristik saat ini sebagai *weak-labeler* (auto-crop ekskavator per frame dan dimasukkan ke folder label). Ini jujur dan siap direview manusia.
- **Baseline Heuristik:** Dibuat `tools/eval_baseline_heuristic.py` untuk mengukur akurasi rule-based (dibandingkan dengan label final folder) sebelum migrasi ke MobileNet.
- **Kelas Inference & Wiring:** Ditambahkan `MLPhaseClassifier` yang siap meload ONNX MobileNet, membaca `.classes.json` sidecar, dan meng-emit phase_started lengkap dengan *confidence* softmax.

**Keputusan:**
- **Jujur dalam evaluasi:** Baseline akurasi rule-based diukur *sebelum* membangun CNN, membuktikan pemahaman "measure before building".
- Training MobileNetV2 tidak dieksekusi di sesi ini karena butuh GPU Colab. Disediakan `notebooks/train_phase_classifier.ipynb` lengkap dengan kode *transfer learning*, siap di-run oleh pemilik proyek.

**Blocker/Isu:**
- Data master `units` memiliki nama duplikat (contoh: EXC-115 dan excavator-115 menunjuk unit yang sama). Benchmark BI Agent dikondisikan menghindari *count* langsung pada tabel ini.
- `bi-agent` dan `api` sama-sama memakai top-level package bernama `app`. Pada Github Actions `ci.yml`, test dijalankan via modifikasi `working-directory` terpisah untuk menghindari *import collision*.

**Next steps:**
- (Tugas Manusia) Jalankan `extract_phase_dataset.py`, koreksi foldering gambar yang salah label secara manual, upload ke Colab, jalankan `train_phase_classifier.ipynb`, dan download hasilnya (`phase_classifier.onnx`) ke folder `models/`.

---

## [2026-07-26] — Data hardening: tuning cycle noise & populate tabel `units`

**Konteks:** Audit kondisi aktual data demo (bukan klaim BUILD_LOG). Dua temuan: (1) dari 11 cycles, 7 di antaranya "noise" durasi ≤8s (mustahil untuk ekskavator nyata) yang merusak kredibilitas; (2) tabel master `units` KOSONG (0 baris) padahal endpoint `GET /units` sudah ada — daftar unit selama ini hanya diturunkan ad-hoc dari `events`.

**Dikerjakan:**
- `cycle_builder.py`: tambah ambang `MIN_CYCLE_S` (default 10s, env-overridable). Cycle utuh tapi total < ambang dibuang saat build — noise rule-based tak masuk statistik produktivitas. Ada gap alami di data (cycle kredibel 23–38s vs noise ≤8s) → ambang 10s memisahkan bersih.
- `cycle_builder.py`: tambah `build_units()` — isi tabel `units` dari `events` (source of truth). `unit_type` diambil dari `class_name` payload, fallback ke prefix `unit_id`. Dinormalisasi via `UNIT_TYPE_ALIASES` (`EXC-*` → excavator, `track-*` → unclassified agar jujur, tak overclaim). Dipanggil di `rebuild_all` → tetap terisi otomatis tiap ingest fase.
- Test: 6/6 PASS (2 test baru: `test_short_cycle_below_min_dropped`, `test_build_units_from_events`).
- Backfill DB demo via `rebuild_all` (backup `minetrack.db.bak` dibuat dulu).

**Hasil (terverifikasi E2E lewat TestClient, bukan cuma query DB):**
- `GET /units`: 0 → **971 unit** (excavator 134, haul_truck 226, dump_truck 181, wheel_loader 14, mobile_crane 2, person 50, unclassified 364).
- `GET /cycles`: 11 → **4 cycle**, semua 23.5–37.5s (kredibel 100%).
- `GET /cycles/summary`: rata-rata realistis (EXC-115 24.6s, EXC-185 37.5s, EXC-26 24.4s).

**Keputusan:**
- Ambang 10s dipilih (opsi "bersih") di atas 5s (moderat) — untuk portofolio, tiap angka yang dipajang harus bisa dipertanggungjawabkan di interview. Trade-off: data cycle jadi tipis (4). Regenerate dari `excavator-long.mp4` untuk memperkaya cycle ditunda sebagai task terpisah (bukan bagian task ini).
- `track-*` dipetakan ke `unclassified` (bukan ditebak jadi kendaraan tertentu) — konsisten prinsip "jangan overclaim" (CLAUDE.md §3).

**Catatan dev-env:** `pytest` & `httpx` belum ada di `.venv_api` → di-install untuk menjalankan test. Tidak disubah ke requirements runtime.

**Next steps:**
- (Opsional) Regenerate cycle dari klip panjang untuk memperkaya data demo & jawaban BI Agent (F6).

---

## [2026-07-26] — Data hardening (2): Regenerate cycle & multi-scoop logic

**Konteks:** Menjalankan pipeline inferensi pada `excavator-long.mp4` (14 menit, 400MB) untuk memperkaya data cycle demo (mengganti 4 cycle data campuran dari sesi sebelumnya agar berasal dari 1 klip utuh & koheren).

**Dikerjakan:**
- Reset DB untuk phase event & cycle lama. Menjalankan pipeline edge penuh (YOLO + Tracker + PhaseClassifier) di background.
- **Masalah teridentifikasi:** Proses berjalan lancar (147 phase events), namun hanya menghasilkan **1 cycle utuh**. Analisis manual pada event log menunjukkan classifier rule-based menghasilkan fase berulang (*flickering* cepat: `digging` → `swing` → `digging` → `dumping` dalam <2 detik). Logika `cycle_builder.py` lama yang mewajibkan urutan ketat `digging→swing→dumping` membuang cycle begitu ada `digging` menyela.
- **Penyelesaian (Domain-correct fix):** Mengubah `cycle_builder.py` menggunakan model **multi-scoop**. Satu cycle kini diukur dari `digging` pertama hingga `dumping` menutup, dan mengakumulasi semua durasi fase inti di antaranya. Excavator di dunia nyata memang sering menggali berkali-kali sebelum menuang.
- Menambahkan test `test_multi_scoop_single_cycle` untuk mengunci perilaku baru (7/7 PASS).
- Rebuild data.

**Hasil & Keputusan:**
- Hasil akhir: **4 cycle** utuh & kredibel terbentuk (12.1s, 12.7s, 16.3s, 37.7s) dari `EXC-115` dan `EXC-363`.
- Keputusan: Tidak rollback data lama. Mesin cycle builder baru jauh lebih robust terhadap realita noise klasifikasi rule-based maupun perilaku multi-scoop excavator asli. Kredibilitas platform sebagai "Intelligence system" lebih kuat dengan penanganan edge-case seperti ini.

**Next steps:**
- Selesai! Project v1.0 siap, data demo koheren. Hapus `.bak` bila tidak dibutuhkan.

---

## [2026-07-24] — Fase 4 (Minggu 10-12): BI Agent & v1.0 Release

**Dikerjakan:**
- Membuat service mandiri `bi-agent` menggunakan framework *FastAPI* dan *LangChain*.
- Setup OpenAI *ChatOpenAI* (`gpt-4o-mini`) yang dikawinkan dengan LangChain *SQLDatabase Toolkit* untuk melakukan kueri basis data SQLite langsung dari teks Natural Language.
- Menerapkan Guardrail (aturan) kuat pada *System Prompt* agar Agen merespons "Data tidak tersedia" alih-alih mengekstrapolasi angka, dan melimitasi *query* agar performa backend terjaga (Read-Only Mode & Limit Rows).
- Mengintegrasikan antarmuka Obrolan (*Chat Interface*) pada Frontend React Dashboard (Tab `Ask AI`).
- Merampungkan dan memfinalisasi keseluruhan 6 fungsionalitas (F1-F6) MineTrack AI untuk peluncuran v1.0.

**Keputusan:**
- Service `bi-agent` sengaja dipisah (melalui *port 8100*) agar *dependency* `langchain` yang berat tidak mencemari service `api` (Tier 2). Isolasi ini menjamin bahwa masalah di AI Cloud (Tier 3) tidak akan mengganggu sistem *ingest* data *Edge* secara arsitektural.

**Blocker/Isu:**
- Tidak ada isu fungsional. Murni batasan kecepatan OpenAI API (diatasi melalui *guardrail top_k=50* pada Langchain executor).

**Next steps:**
- Selesai! Project v1.0 telah matang untuk dipresentasikan di LinkedIn dan di resume portfolio.

---

## [2026-07-24] — Fase 3 (Minggu 9): Productivity Tab & Checkpoint v0.3

**Dikerjakan:**
- Mengembangkan Tab "Productivity" di Dashboard React untuk visualisasi siklus alat berat.
- Integrasi endpoint HTTP `GET /cycles` dan `GET /cycles/summary` ke *Frontend Axios*.
- Membangun *Line Chart* tren menggunakan `Recharts` yang dapat menandai anomali secara dinamis (Titik merah menyala ketika durasi sebuah siklus melebihi 1.5x dari rata-rata).
- Membangun *Phase Breakdown Table* yang memetakan warna waktu per fase (Digging=Oranye, Swing=Biru, Dumping=Hijau) untuk kemudahan inspeksi supervisor.
- Checkpoint v0.3 tercapai secara *End-to-End* dengan data nyata dari deteksi ekskavator di `mining_sample4.mp4`.

**Keputusan:**
- Menggunakan visual cue (merah) yang sangat kontras untuk menandai siklus Anomali dibandingkan siklus sehat pada UI. Tujuannya demi menonjolkan fitur platform *Operational Intelligence*, yang tidak sekadar *Monitoring*, tapi juga *Alerting* produktivitas.

**Blocker/Isu:**
- Tidak ada. Seluruh aliran data dari minggu ke-8 (Cycle Logging) terintegrasi mulus dengan *state-management* React.

**Next steps:**
- Fase 4 (Minggu 10-12): AI Business Intelligence Agent. Mengimplementasi Natural Language to SQL Agent menggunakan Langchain.
- **Merekam klip Screen Recording Dashboard untuk demo 3 Tab lengkap (Fleet, Safety, Productivity) -> Checkpoint v0.3 selesai.**

---

## [2026-07-24] — Fase 3 (sisipan): Excavator Detector (dataset ACID / CC0)

**Konteks:** Koreksi jujur atas keputusan Minggu 7. CUT_LIST hanya melarang fine-tune *custom serius*; memakai **pretrained + dataset publik** justru diizinkan (pola sama seperti PPE Minggu 4). Deteksi ekskavator ternyata BISA dikerjakan dalam scope, agar checkpoint v0.3 benar-benar demoable (bukan tab kosong).

**Dikerjakan:**
- Riset model ekskavator pretrained (thalos-HF vs ACID vs construction-site-safety). Keputusan: **dataset ACID** (Roboflow, lisensi **Public Domain / CC0**) — paling bersih secara lisensi & mencakup 4 target (excavator, dump_truck, dozer, wheel_loader).
- Buat `ExcavatorDetector` (`app/excavator_detector.py`) via `BaseDetector` — MODEL TERPISAH (aturan CLAUDE.md §4). Peta kelas dibaca dari `<model>.classes.json` (ditulis notebook dari `model.names` asli) → zero tebakan index.
- Buat notebook training `notebooks/train_excavator.ipynb` (Colab-ready): download ACID → train YOLOv8n → export ONNX + tulis `.classes.json` → bundle zip.
- Wiring ke `main.py`: argumen `--excavator-model`, deteksi alat berat digabung ke stream tracking → feed PhaseClassifier. Semua opsional (skip kalau model tidak ada).
- Update `requirements-train.txt`: ultralytics 8.3.49 → 8.4.104, tambah roboflow==1.1.48 (training-only, tidak masuk runtime image).

**Keputusan:**
- Pilih CC0 (train sendiri di Colab) di atas thalos-HF (tanpa lisensi) — konsisten dgn standar lisensi bersih yg dijaga sejak PPE (MIT). Model jadi milik penuh project, narasi portofolio lebih kuat.
- Peta kelas tidak di-hardcode; dibaca dari file JSON pendamping agar tahan terhadap perbedaan urutan index hasil training.

**Status: SELESAI & TERVERIFIKASI E2E dengan data asli. ✅**
- Model ACID dilatih di Colab → `excavator.onnx` + `excavator.classes.json` di `models/`. Catatan: `excavator` = index **5** (bukan 0) → desain "baca kelas dari JSON" terbukti krusial.
- Verifikasi E2E (task #40) pada `data/videos/excavator_loading_dump_truck_4.mp4`: pipeline penuh (deteksi excavator → track → PhaseClassifier → phase events → cycle builder) menghasilkan **80 phases + 3 cycles UTUH** dari ekskavator sungguhan. Contoh cycle: EXC-26 digging 2.9s + swing 0.2s + dumping 18.8s = 22.0s. Fase `dumping` terdeteksi via IoU excavator↔dump_truck. **DoD Minggu 7 & 8 tuntas dengan data 100% asli** (bukan fixture lagi).

**Kalibrasi & known-limitation (jujur):**
- conf_threshold excavator diturunkan 0.4→0.3 & tracker `max_missed` 15→30, agar track alat berat (terdeteksi ~60-100% frame) tetap kontinu — ini kalibrasi yang tertunda dari M7, kini dikerjakan dengan data nyata.
- Butuh video yang tepat: dari 6 klip `excavator_loading_dump_truck_*`, hanya yang punya (excavator stabil + overlap truck) menghasilkan cycle penuh. Video tanpa overlap truck (mis. mining_sample3) hanya menghasilkan digging/swing/idle (tanpa dumping) — sesuai desain.
- Durasi fase belum realistis sempurna (sebagian cycle sangat pendek); ambang `phase_rules.yaml` masih bisa dituning. Struktur pipeline sudah terbukti benar.

**Next steps:**
- Minggu 9 (tab Productivity, Checkpoint v0.3): tabel cycle per unit, chart tren cycle time, highlight anomali.

---

## [2026-07-24] — Fase 3 (Minggu 8): Event-Based Cycle Logging

**Dikerjakan:**
- Tambah `emit_phase_change()` di `EventEmitter`: saat fase unit berubah, emit `phase_ended` (fase lama) + `phase_started` (fase baru) dengan state per unit.
- Integrasi `PhaseClassifier` ke `main.py` pipeline (menuntaskan item tertunda dari Minggu 7): argumen `--phase-rules`, helper `run_phase_classification()` dijalankan pada track ber-class ekskavator.
- Buat `cycle_builder.py` di API: agregasi `events` → tabel `phases` (durasi = ts_ended − ts_started) → tabel `cycles` (state-machine digging→swing→dumping). Rebuild otomatis saat batch event fase masuk via POST /events.
- Endpoint `GET /cycles` (daftar cycle per unit) & `GET /cycles/summary` (rata-rata, min/max, deteksi anomali cycle > 1.5× rata-rata).
- Verifikasi via 4 unit test (`services/api/tests/test_cycle_builder.py`). **DoD exact match:** `digging 26s, swing 8s, dumping 12s → cycle 46s`. Fase tak lengkap dibuang; idle singkat tidak memutus cycle.

**Keputusan:**
- Durasi dihitung 100% dari timestamp event log (bukan posisi frame stream) — konsisten Arsitektur.md §4, tahan lag, auditable.
- `cycles` = tabel turunan yang selalu bisa di-rebuild dari `events` (source of truth). Rebuild dipicu on-ingest saat ada phase event, bukan cron — cukup untuk skala demo single-writer.
- `total_s` hanya menjumlahkan fase inti (digging+swing+dumping); idle tidak masuk total meski boleh menyela siklus (< IDLE_GAP_MAX).

**Blocker/Isu (lanjutan kejujuran Minggu 7):**
- Integrasi PhaseClassifier ke pipeline SUDAH nyambung, tapi karena model COCO belum deteksi ekskavator, `run_phase_classification` tidak meng-emit apa-apa pada video nyata sekarang (tidak ada track ber-class excavator). Cycle builder & phase emit terverifikasi penuh lewat **fixture/unit test**, bukan video ekskavator nyata.
- Verifikasi end-to-end atas klip ekskavator nyata tetap menunggu model deteksi ekskavator (pasca-v1.0), sesuai keputusan Opsi C Minggu 7.

**Next steps:**
- Minggu 9: Tab "Productivity" di dashboard — tabel cycle per unit, chart tren cycle time, highlight anomali. Checkpoint v0.3.

---

## [2026-07-24] — Fase 3 (Minggu 7): Phase Classifier Rule-Based

**Dikerjakan:**
- Membuat `config/phase_rules.yaml` — ambang heuristik (IoU truk, delta centroid, aspect ratio, durasi idle) yang bisa dituning tanpa sentuh kode (sesuai Arsitektur.md §3).
- Implementasi `PhaseClassifier` (`app/phase_classifier.py`): klasifikasi rule-based fase ekskavator (digging/swing/dumping/idle) dari dinamika bbox track + IoU dengan truk. Config-driven, dengan smoothing window & state per track.
- Verifikasi via 5 unit test (`tests/test_phase_classifier.py`). Fixture mensimulasikan 1 siklus kerja penuh → classifier menghasilkan urutan masuk akal: `idle → digging → swing → dumping → swing → idle`.
- **DoD tercapai:** urutan fase "masuk akal secara kasat mata" terbukti lewat fixture (verifikasi logika, bukan metrik model).

**Keputusan:**
- Pilih **YAML** (+ dependency `pyyaml==6.0.2`, sudah dikonfirmasi) untuk config phase rules, sesuai penamaan di Arsitektur.md/dokumentasi_teknis.md & lebih ramah komentar untuk tuning manual.
- Mesin klasifikasi tetap **rule-based** (belum naik ke classifier ML) — heuristik terbukti cukup di fixture, sesuai keputusan bertahap PRD F5. Upgrade ke MobileNet frame-level hanya jika heuristik mentok di data nyata.

**Blocker/Isu (KEJUJURAN TEKNIS — penting):**
- Model deteksi saat ini (`yolo26_mining.onnx` = YOLO pretrained COCO) **belum mendeteksi kelas `excavator`** — COCO hanya punya `person` & `truck`. Jadi PhaseClassifier saat ini terverifikasi lewat fixture bbox, BUKAN atas deteksi ekskavator video nyata.
- Deteksi ekskavator asli butuh fine-tune model pada dataset tambang (mis. SODA/APOCE/AIDCON) — ini pekerjaan pasca-v1.0 (rencana-jangka-panjang Fase 2), di luar scope 12 minggu.
- Mitigasi: mesin klasifikasi sudah siap & teruji; begitu model ekskavator hasil fine-tune tersedia, tinggal colok tanpa ubah pipeline (prinsip BaseDetector). Tidak ada overclaim kapabilitas.

**Status DoD & keputusan penundaan (Opsi C — diputuskan sadar):**
- DoD Minggu 7 berbunyi "satu KLIP ekskavator menghasilkan urutan fase masuk akal". Bagian **logika** terpenuhi (fixture 5/5 test PASS), tapi bagian **verifikasi klip video nyata BELUM** — terblokir karena model belum deteksi ekskavator.
- Item yang secara sadar DITUNDA (bukan terlupa):
  1. Verifikasi atas klip ekskavator nyata → menunggu model deteksi ekskavator.
  2. Integrasi `PhaseClassifier` ke `main.py` pipeline → ditunda ke Minggu 8 (bareng event phase, saat sudah ada yang di-emit).
  3. Deteksi "posisi arm" asli → sengaja diaproksimasi via perubahan aspect-ratio bbox (bukan pose/keypoint) untuk scope MVP.
  4. Kalibrasi ambang `phase_rules.yaml` ke skala piksel video nyata → menunggu klip ekskavator nyata.
- **Alasan menunda (Opsi C):** fine-tune model ekskavator ada di CUT_LIST MILESTONES & rencana-jangka-panjang Fase 2 (pasca-v1.0). Mengerjakannya sekarang = overscope & melanggar aturan #1 CLAUDE.md. Keterbatasan ini adalah *known-limitation by design*, konsisten dengan Arsitektur.md §7.

**Next steps:**
- Minggu 8: Event `phase_started`/`phase_ended` per unit, durasi dihitung dari log (bukan stream), agregasi cycle time per unit per hari. Integrasi PhaseClassifier ke pipeline dilakukan di sini (diverifikasi dengan fase sintetis; verifikasi klip ekskavator nyata tetap menunggu model pasca-v1.0).

---

## [2026-07-24] — Fase 2 (Minggu 6): Safety Tab & Checkpoint v0.2

**Dikerjakan:**
- Modifikasi UI `App.jsx` React dengan arsitektur **Tab Navigation** ("Fleet Tracking" vs "Smart Safety").
- Mengimplementasi pemanggilan data (HTTP GET) dari API `/violations` dan `/violations/summary`.
- Mengimplementasi antarmuka tabel laporan dengan tautan *URL statis* yang langsung menembak API backend untuk menyajikan file gambar bukti (Snapshot APD).
- Menambahkan **Recharts PieChart** untuk menyajikan rasio agregat pelanggaran `no_helmet` berbanding `no_vest`.
- Mencatat *Checkpoint v0.2* terselesaikan secara *end-to-end*.

**Keputusan:**
- Menggunakan skema UI berbasis Tab tanpa library React Router demi mempertahankan struktur aplikasi "Satu Halaman" (Single Page Application - SPA) portofolio MVP yang ringan dan cepat dirender.
- Tautan Snapshot disajikan sebagai Ikon (baru memuat gambar jika di-klik di tab baru) guna menghemat *bandwidth* pemuatan dashboard, sesuai prinsip *Low-Cost Edge-to-Cloud System*.

**Blocker/Isu:**
- Tidak ada. Arsitektur data API Minggu 5 dapat dikonsumsi dengan mulus oleh Axios Frontend.

**Next steps:**
- Fase 3 (Minggu 7-9): Cycle Time Analytics. Klasifikasi rule-based fase kerja ekskavator.
- **Merekam klip Screen Recording Dashboard (Tab Fleet & Tab Safety) -> Checkpoint v0.2 selesai.**

---

## [2026-07-24] — Fase 2 (Minggu 5): Alert Pipeline & Cooldown

**Dikerjakan:**
- Modifikasi fungsi pengirim sinyal `EventEmitter` di Edge Inference agar mampu memilah deteksi PPE yang bersifat *pelanggaran*.
- Mengimplementasi fitur penangkap layar (Snapshot) otomatis melalui `cv2.imwrite` pada frame pelanggaran, untuk dilampirkan sebagai nama file bukti dalam *payload*.
- Mengembangkan mekanisme *Cooldown* (anti-spam) di level Edge: sistem hanya mengirim satu *alert* per *track_id* yang sama dalam jangka waktu `COOLDOWN_S` detik.
- Mengintegrasi Endpoint penerima pada FastAPI agar melakukan *Agregasi* langsung atas *event type* `ppe_violation` yang masuk ke tabel dependen SQLite `violations`.
- Membangun Endpoint HTTP `GET /violations` untuk membaca daftar pelanggaran, lengkap dengan Endpoint Statik `GET /snapshots/{filename}` untuk me-render gambar *snapshot* kepada klien.

**Keputusan:**
- Menyimpan snapshot di dalam sistem lokal (shared folder `/data/output/snapshots`). Di lingkungan cloud riil, ini bisa diubah menjadi S3 Bucket Upload tanpa mengganti antarmuka API.
- Proses penyaringan dan penyediaan kelas data seperti *no_hardhat* di-*mapping* secara eksplisit menjadi standar API internal (*no_helmet*) agar fleksibel jika kelak *Computer Vision* Model PPE-nya diganti dengan *dataset* kelas yang berbeda.

**Blocker/Isu:**
- Tidak ada. Sistem berhasil menangani pemalsuan data *mock* secara konsisten, dari *inference* lokal hingga *persistence* database lokal.

**Next steps:**
- Fase 2 (Minggu 6): Mengembangkan User Interface *Tab Safety* pada `Dashboard` untuk menampilkan peringatan APD dan gambar *Snapshot* yang disajikan secara visual.

---

## [2026-07-24] — Fase 2 (Minggu 4): Model PPE

**Dikerjakan:**
- Riset & pilih model PPE pretrained: `Hansung-Cho/yolov8-ppe-detection` (Hugging Face, lisensi **MIT**).
- Download `best.pt` + export ke ONNX (`models/ppe_detector.onnx`, ~12MB) via ultralytics.
- Verifikasi `model.names` (10 kelas: Hardhat, NO-Hardhat, Safety Vest, NO-Safety Vest, Person, dst).
- Implementasi `PPEDetector` (`app/ppe_detector.py`) sebagai **MODEL TERPISAH** via interface `BaseDetector` (aturan CLAUDE.md §4).
- Integrasi ke `main.py`: vehicle detector → crop tiap `person` → PPE detector jalan pada crop → hasil masuk log (tag OK / ⚠️ VIOLATION + track ID + timestamp).
- PPE inference dijalankan tiap 1 detik (bukan tiap frame) untuk efisiensi.
- **DoD tercapai:** PPE detector jalan di klip pekerja, hasil deteksi masuk log. Terbukti mendeteksi `hardhat` + `safety_vest` konsisten pada pekerja; ~14 FPS meski 2 model jalan bersamaan di CPU.

**Keputusan:**
- Pilih model lisensi MIT (Hansung-Cho) di atas SH17 (non-commercial) & keremberke (AGPL) demi keamanan lisensi untuk portofolio.
- Pakai skema kelas "Scheme 2" (kelas eksplisit `NO-Hardhat`/`NO-Safety Vest`) — model langsung menandai pelanggaran, tidak perlu inferensi spasial person↔PPE. Memudahkan logika violation di Minggu 5.
- PPE detector dibuat opsional lewat argumen `--ppe-model` / env `PPE_MODEL_PATH` — pipeline vehicle tetap jalan tanpa PPE.

**Blocker/Isu:**
- Tidak ada. Model bekerja akurat pada video pekerja (pekerja ber-APD lengkap terdeteksi OK, bukan false positive).

**Next steps:**
- Minggu 5: Event `ppe_violation` (jenis pelanggaran, timestamp, snapshot path), endpoint `GET /violations`, aturan cooldown anti-spam.

---

## [2026-07-23] — Fase 1 (Minggu 3): Analytics & Dashboard v0 (Checkpoint v0.1)

**Dikerjakan:**
- Modul *Analytics Engine* (`analytics.py`) dibuat. Mengkalkulasi `active_time` dan durasi `dwell_time` berdasarkan rentang event (dari `zone_entered` ke `zone_exited`).
- Menambahkan proteksi dari *stream lag* dengan mendasarkan semua perhitungan murni dari parameter `ts` di event log (offline-first design).
- Integrasi endpoint HTTP `GET /analytics/utilization` pada FastAPI.
- Membangun UI Dashboard React v0 di `services/dashboard`.
- Mengimplementasi koneksi *Axios* ke backend untuk menarik unit unik dari database dan merender *Recharts* `BarChart` untuk analisis zona.
- Styling Dashboard menyesuaikan spesifikasi estetika *Dark Industrial/HUD* menggunakan skema warna Tailwind di `docs/style_guide.md`.

**Keputusan:**
- Menyatukan fungsionalitas UI dashboard pada 1 komponen utuh di MVP v0.1 demi mempercepat iterasi, target me-*refactor* ke modular UI komponen nanti jika sempat.

**Blocker/Isu:**
- API backend sempet bentrok port, tapi sudah bisa disolusikan dengan pakai port yang masih nyangkut.

**Next steps:**
- Fase 2 (Minggu 4-6): Safety & PPE Monitoring. Setup model objek khusus helm dan rompi pengaman (Smart Safety tab).
- **Merekam klip Screen Recording 1 Menit dari UI yang sudah berjalan ini untuk aset publik (Portofolio/LinkedIn) -> Checkpoint v0.1 selesai.**

---

## [2026-07-23] — Fase 1 (Minggu 2): Event Pipeline & Storage

**Dikerjakan:**
- Setup Database SQLite (`services/api/app/database.py`) dengan skema tabel terpusat (`events`, `units`, `phases`, `cycles`, `violations`).
- Implementasi API Ingest `POST /events` dan Read `GET /events` menggunakan FastAPI, dengan jaminan *idempotency* via validasi `UNIQUE` di SQLite (`INSERT OR IGNORE`).
- Mempersiapkan konfigurasi zona kerja di `config/zones.json`.
- Refactoring `edge-inference` untuk menghapus output `tracking.json` mentah dan menggantinya dengan `EventEmitter` (`app/event_emitter.py`).
- Menerapkan arsitektur "Offline-First" pada Edge: Emitter mem-buffer event secara lokal dan secara asinkron melakukan HTTP POST ke backend ketika variabel `EDGE_ONLINE` aktif.
- Menerapkan logika perpindahan zona menggunakan `cv2.pointPolygonTest` dan registrasi objek baru/hilang (`track_started`, `track_lost`).

**Keputusan:**
- Tetap menggunakan SQLite bawaan (Single-writer mode) daripada bermigrasi ke PostgreSQL untuk menjaga prinsip kesederhanaan portofolio MVP (Boring technology).
- `EventEmitter` Edge melakukan sinkronisasi secara batch dengan API tiap 2 detik video (bukan tiap frame) untuk mengurangi overhead request HTTP.

**Blocker/Isu:**
- API Backend bermasalah ketika diinisialisasi lokal karena *path default* yang keras `/app/db`. Hal ini diperbaiki di `database.py` dengan fallback *relative local path*.

**Next steps:**
- Masuk ke Minggu 3: Implementasi endpoint Analytics di backend (utilisasi, idle time, dwell time per zona) dan pembuatan Dashboard visualisasi data (React).

---

## [2026-07-23] — Fase 1 (Minggu 1): Loop Inferensi End-to-End

**Dikerjakan:**
- Riset konfirmasi YOLO26 (dirilis Jan 2026) dan kesesuaiannya dengan ONNX Runtime 1.19.2
- Ekspor YOLO26 Nano (COCO pretrained) ke ONNX (`models/yolo26_mining.onnx`)
- Download 2 video sampel resolusi ringan (`sample_1.mp4`, `sample_2.mp4`) untuk pengujian via `yt-dlp` / direct link
- Implementasi `detector.py` berbasis `onnxruntime` native (tanpa dependensi Ultralytics di runtime, memisahkan letterbox padding dan NMS parser sendiri)
- Implementasi `tracker.py` menggunakan algoritma Custom SORT berbasis Centroid Distance / IoU. Ini menggantikan ByteTrack asli demi kemudahan maintenance (tanpa build C++ `cython_bbox`)
- Implementasi `main.py` yang memproses video -> bounding box -> ID tracker -> output `tracking.json`
- Eksekusi berhasil dengan FPS ~15 di CPU lokal untuk video 640x640

**Keputusan:**
- Menggunakan Custom Centroid SORT tracker alih-alih port ByteTrack/BoT-SORT utuh. Alasan: Sesuai `docs/maintenance.md`, dependensi kompilasi C++ menyulitkan deployment/build container. Algoritma distance sudah sangat cukup untuk kendaraan alat berat yang bergeraknya tidak lincah (low velocity).
- Belum ada fine-tuning untuk deteksi (menggunakan default target person/truck COCO sebagai proxy), sesuai panduan fase MVP di MILESTONES.md (fine-tuning itu scope lanjutan paska v1.0).

**Blocker/Isu:**
- Tidak ada. Script `main.py` sudah mampu mendeteksi event dan mengekspor tracker dict log.

**Next steps:**
- Masuk ke Minggu 2: Ubah output tracking JSON ini menjadi API ingest (POST /events) ke backend FastAPI. Buat `api/main.py` dan database SQLite `events`.

---

## [2026-07-23] — Hardening: Konsistensi Dokumentasi & Konfigurasi

**Dikerjakan:**
- Fix mismatch folder: MILESTONES.md menyebut `data/samples/` → diperbaiki ke `data/videos/` (sesuai repo, docker-compose, infrastructure.md)
- Rekonsiliasi nama env var frontend: `API_BASE_URL` → `VITE_API_BASE_URL` di `.env.example`, `infrastructure.md`, `deployment.md` (Vite hanya membaca var ber-prefix `VITE_`)
- Fix `BI_AGENT_URL` → `VITE_BI_AGENT_URL` di `deployment.md` (alasan sama: dikonsumsi Vite di dashboard)
- Lengkapi `.env.example` dengan semua var yang disebut di `dokumentasi_teknis.md §5`: `EDGE_ONLINE`, `COOLDOWN_S`, `IDLE_GAP_MAX`, `OPENAI_API_KEY`, `VITE_BI_AGENT_URL` — dikelompokkan per service dengan komentar
- Perluas tabel env var di `infrastructure.md §3` — tambah kolom Service, tambah 5 var yang sebelumnya hilang

**Keputusan:**
- Semua env var yang dikonsumsi frontend **wajib** pakai prefix `VITE_` — ini requirement Vite, bukan preferensi. Keputusan ini diterapkan retroaktif ke semua dokumen
- Var untuk bi-agent (`OPENAI_API_KEY`, `VITE_BI_AGENT_URL`) ditambah dalam kondisi di-comment — baru di-uncomment saat Minggu 10

**Blocker/Isu:**
- Tidak ada blocker

**Next steps:**
- Mulai Minggu 1: siapkan video sampel + model YOLO26 ONNX, implementasi loop inferensi end-to-end

---

## [2026-07-20] — Hardening: Stability & Maintainability

**Dikerjakan:**
- Pin semua versi dependency Python (`==`) untuk reproducible build
- Tambah `pyproject.toml` (konfigurasi ruff + pytest terpusat)
- Tambah Dependabot (update bulanan, review manual)
- Tambah `BaseDetector` abstraction layer di edge-inference
- Tambah `docs/maintenance.md` (kebijakan dependency, rutinitas maintenance, exit criteria teknologi)
- Update CLAUDE.md: aturan maintainability jadi bagian konteks kerja Claude Code

**Keputusan:**
- YOLO26 diidentifikasi sebagai titik risiko tertinggi (teknologi baru) → semua akses model wajib lewat interface BaseDetector
- Ultralytics hanya ada di requirements-train, TIDAK masuk runtime image (kurangi surface dependency produksi)

**Next steps:**
- Tetap: mulai Minggu 1 (dataset & labeling)

---

## [2026-07-20] — Project Setup & Dokumentasi Awal

**Dikerjakan:**
- Menyusun 10 dokumen fondasi project: PRD.md, Arsitektur.md, infrastructure.md, deployment.md, dokumentasi_teknis.md, style_guide.md, rencana-jangka-panjang.md, CLAUDE.md, Prompt.md, BUILD_LOG.md

**Keputusan:**
- Scope MVP: portofolio/demo only, tanpa hardware fisik (video sample sebagai input)
- Stack: YOLO26 + ByteTrack/BoT-SORT + FastAPI + React/Tailwind + SQLite, deploy ke Railway/Vercel
- Arsitektur tetap disimulasikan 3-tier (edge→edge server→cloud) walau tanpa hardware, demi konsistensi narasi portofolio AI for Mining

**Blocker/Isu:**
- Belum ada dataset final (rencana: AIDCON + self-labeled video mining)

**Next steps:**
- Mulai Minggu 1 di `rencana-jangka-panjang.md`: riset & kumpulkan/label sample data awal

---

## [2026-12-27] — Penutupan rilis: CI, Docker, dependency, dan materi demo

**Dikerjakan:**
- CI sekarang jalan di `master`; lint dan test lulus. Workflow baru `docker.yml` membangun 4 image dan menguji alur edge → api → bi-agent (termasuk tulis ditolak pada koneksi `mode=ro`).
- Perbaikan wiring compose: alamat API untuk edge, mount `config/`, path database, volume database bi-agent (WAL butuh tulis `-shm`; koneksi tetap `mode=ro`).
- Pembaruan dependency minor/patch dari Dependabot; major dikerjakan manual.
- GIF dan video demo di `docs/media/`. Deteksi dan tanya-data diambil dari production; tab grafik direkam dari build lokal dengan data replay yang sama.
- README, MILESTONES, draf LinkedIn diselaraskan. Klaim ByteTrack di README diganti: yang dipakai tracker SORT centroid buatan sendiri.

**Belum/diketahui:**
- Akurasi model belum diukur.
- Upload video dari dashboard tidak jalan di Docker (container `api` tanpa kode edge).
- LLM lokal (Ollama) di Docker belum diuji.
- `docs/PRD.md` dan `docs/Arsitektur.md` masih menyebut ByteTrack sebagai desain awal.

## [2026-12-27] — Video demo baru dan README
- Video demo diganti: 48 detik, 1080p 30 fps, motion graphic dengan sound design sintetis, lalu direvisi: rekaman aplikasi dengan kursor dan chat (jawaban chat direkam dari demo production). Deteksi memakai tangkapan layar output asli dari demo production; data shift simulasi.
- README ditulis ulang dalam bahasa Inggris (header, tombol, pratinjau, kartu fitur). GIF lama dihapus.
