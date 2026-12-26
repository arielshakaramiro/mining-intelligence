# Draf Postingan LinkedIn — MineTrack AI

## Draf utama: rilis (pakai yang ini)

Lampirkan `docs/media/minetrack-demo.mp4`. Jangan sebut angka akurasi.

### Bahasa Indonesia
Saya merilis MineTrack AI, proyek portofolio tentang intelijen operasional tambang.

Yang bisa dicoba langsung di browser:
- Deteksi alat berat pada rekaman contoh atau foto/video sendiri (diproses di browser)
- Utilisasi, dwell time per zona, dan cycle time ekskavator dari event log
- Daftar pelanggaran APD
- Tanya data dalam bahasa natural, dijawab lewat query SQL read-only yang bisa dilihat

Catatan jujur: semua data operasional adalah simulasi, belum pernah dipakai di tambang, dan akurasi model belum saya ukur.

Demo: https://minetrack-replay.vercel.app
Kode: https://github.com/arielshakaramiro/mining-intelligence

#AIEngineer #ComputerVision #LLM #Mining

### English
I've released MineTrack AI, a portfolio project on mining operations intelligence.

What you can try in the browser:
- Heavy-equipment detection on sample footage or your own photo/video (processed in the browser)
- Utilisation, zone dwell time and excavator cycle time computed from event logs
- A PPE violation log
- Natural-language questions answered with read-only SQL you can inspect

To be clear: all operational data is simulated, it has not been used at a real mine, and I have not measured model accuracy.

Demo: https://minetrack-replay.vercel.app
Code: https://github.com/arielshakaramiro/mining-intelligence

Sample footage in the video: KEmel49, R a mueller, KaiKemmann (Wikimedia Commons, CC BY-SA 4.0).

---

# Arsip draf mingguan

> Draf lama di bawah ini belum diselaraskan dengan produk sekarang dan memuat klaim yang belum diverifikasi ulang. Jangan diposting tanpa dicek.

## 🚀 Minggu 1: Edge Inference & Tracker

### 💡 Cara Pembuatan Aset Visual
1. Pastikan video `mining_sample2.mp4` ada di folder `data/videos/`.
2. Jalankan perintah inference: 
   `python services/edge-inference/app/main.py --video data/videos/mining_sample2.mp4 --output data/output/tracking_mining2.json`
3. Edit `visualize.py` untuk menunjuk ke nama file di atas, lalu jalankan `python visualize.py`.
4. Upload video hasil render (`tracked_mining2.mp4`) ke LinkedIn.

### Versi Bahasa Indonesia
**Judul:** Membangun Computer Vision pipeline tanpa bloated dependencies
**Caption:**
Memulai perjalanan membangun MineTrack AI (Platform Intelijen Operasional Tambang). Minggu ini fokus pada layer paling bawah: *Edge Inference*.

Banyak tutorial mengajarkan deploy model YOLO menggunakan library aslinya, yang seringkali membawa banyak dependensi tak perlu ke dalam Docker image produksi. Untuk proyek ini, saya memilih rute yang lebih ramping:
1. Mengekspor model YOLO26 ke ONNX.
2. Menjalankan inferensi sepenuhnya menggunakan `onnxruntime` murni (tanpa PyTorch).
3. Mengimplementasikan SORT (Centroid) Tracker kustom dari nol dengan Scipy untuk menghindari *build hell* C++ di lingkungan Edge.

Hasilnya? Pipeline pendeteksian alat berat yang berjalan stabil 15 FPS di CPU, persisten menjaga ID objek, dan sangat ringan untuk di-deploy ke edge device di area tambang.

Next step: Mengubah bounding box mentah ini menjadi data operasional lewat Event-Based Logging.

#AI #ComputerVision #YOLO #EdgeComputing #MiningTech

### English Version
**Title:** Building a lightweight Computer Vision pipeline from scratch
**Caption:**
Kicking off my journey building MineTrack AI (Mining Operations Intelligence Platform). This week, I focused on the lowest layer: *Edge Inference*.

While many tutorials show how to deploy YOLO using its native library, doing so often introduces heavy, unnecessary dependencies into production Docker images. For this project, I took a leaner route:
1. Exporting the YOLO26 model to ONNX.
2. Running inference purely using `onnxruntime` (dropping PyTorch completely).
3. Implementing a custom SORT (Centroid) Tracker from scratch using Scipy to avoid C++ build hell in Edge environments.

The result? A heavy equipment detection pipeline that runs stably at 15 FPS on CPU, persistently tracks object IDs, and is lightweight enough to be deployed on edge devices in remote mining areas.

Next up: Transforming these raw bounding boxes into operational insights via Event-Based Logging.

#AI #ComputerVision #MachineLearning #EdgeComputing #YOLO

---

## 📡 Minggu 2: Event Pipeline & Offline-First Architecture

### 💡 Cara Pembuatan Aset Visual
Gunakan **Screen Recording (Split Screen)** berdurasi ~30 detik:
- **Terminal Kiri:** Jalankan `python services/edge-inference/app/main.py`. Sorot teks log saat sistem memunculkan `[EVENT] track_started` dan `[SYNC] Berhasil mengirim...`.
- **Layar Kanan:** Buka aplikasi DB Browser for SQLite (atau VS Code extension). Tampilkan tabel `events` di file `minetrack.db`. Lakukan *refresh* berkala untuk mendemonstrasikan bahwa data dari terminal kiri berhasil masuk secara *real-time* ke database melalui HTTP POST.
- *(Opsional)* Tambahkan gambar diagram sketsa arsitektur (Excalidraw): `[Kamera Edge] -> (Buffer) -> [FastAPI] -> [SQLite]`.

### Versi Bahasa Indonesia
**Judul:** Merancang arsitektur AI untuk area tanpa internet stabil
**Caption:**
Progres Minggu 2 MineTrack AI: Memecahkan masalah konektivitas di tambang.

Mendeploy AI di area pertambangan punya satu musuh utama: koneksi internet yang putus-nyambung. Sistem yang mencoba melakukan *video streaming* atau *live socket* langsung ke cloud pasti akan gagal.

Oleh karena itu, saya merancang arsitektur *Offline-First*:
1. **Edge Emitter:** Daripada mengirim *bounding box* tiap frame, Edge Device hanya mengirim sinyal saat ada kejadian penting (`track_started`, `zone_entered`, `zone_exited`).
2. **Local Buffer:** Saat internet mati, event ditampung di memori lokal (SQLite/Buffer).
3. **Idempotent Sync:** Saat koneksi pulih, batch data dikirim ke Cloud via HTTP POST. API FastAPI saya lindungi dengan validasi *idempotency* (INSERT OR IGNORE) untuk menjamin tidak ada duplikasi data akibat *retry*.

AI yang hebat tidak ada gunanya jika arsitektur sistem pendukungnya rapuh. 

#SystemArchitecture #OfflineFirst #FastAPI #AIforIndustry #SoftwareEngineering

### English Version
**Title:** Designing AI architecture for areas without stable internet
**Caption:**
Week 2 progress on MineTrack AI: Solving connectivity issues in mining sites.

Deploying AI in remote mining areas has one main enemy: intermittent internet connections. Systems that attempt to live stream video or maintain open web sockets to the cloud are bound to fail.

To tackle this, I designed an *Offline-First* architecture:
1. **Edge Emitter:** Instead of streaming bounding boxes frame-by-frame, the Edge Device only emits signals when significant events occur (e.g., `track_started`, `zone_entered`, `zone_exited`).
2. **Local Buffer:** When the internet drops, events are queued in local memory.
3. **Idempotent Sync:** Once connectivity is restored, batched data is sent to the Cloud via HTTP POST. The FastAPI backend is protected by *idempotency* validation (INSERT OR IGNORE) to guarantee zero data duplication during retries.

Great AI models are useless if the underlying system architecture is fragile.

#SystemArchitecture #SoftwareEngineering #Backend #FastAPI #AI

---

## 📊 Minggu 3 (Checkpoint v0.1): Dashboard & Analytics 

### 💡 Cara Pembuatan Aset Visual
Gunakan **Screen Recording** berdurasi maksimal 1 menit pada UI React:
1. **[0:00 - 0:10]** Tampilkan dashboard secara *fullscreen*. Sorot status "Edge Node: Online" di pojok kanan atas.
2. **[0:10 - 0:30]** Arahkan kursor ke *Sidebar Kiri* (Active Units). Klik unit pertama. Sorot angka "Utilization %" dan "Active Time" yang muncul seketika secara dinamis dari API.
3. **[0:30 - 0:45]** Klik unit kedua. Sorot grafik batang "Dwell Time per Zone" di bawahnya yang berubah secara reaktif sesuai durasi keberadaan objek di zona tertentu.
4. **[0:45 - 1:00]** Sorot kotak "Safety & Compliance" yang masih redup sebagai *teaser* untuk fitur Fase 2 di minggu berikutnya.

### Versi Bahasa Indonesia
**Judul:** Mengubah piksel video menjadi metrik bisnis 
**Caption:**
Milestone v0.1 MineTrack AI tercapai! 🚀

Setelah membangun layer Computer Vision di Edge (Minggu 1) dan Arsitektur Data Pipeline (Minggu 2), minggu ini saya menyelesaikan ujung rantainya: *Analytics Engine & Dashboard*.

Satu pelajaran penting yang saya terapkan di sini adalah **Stream-Lag Immunity**. 
Sistem tidak menghitung durasi "idle" atau "utilisasi" alat berat berdasarkan *frame video* (karena jika stream nge-lag, perhitungan akan cacat). Sebaliknya, *Analytics Engine* di backend secara murni menghitung durasi berdasarkan stempel waktu absolut (timestamps) dari *event log* yang dikirim Edge. 

Hasilnya, manajer tambang sekarang memiliki dasbor interaktif berbasis React untuk memantau performa unit mereka tanpa pusing soal kompleksitas AI di belakangnya. 

Bulan depan, saya akan masuk ke Fase 2: Menambahkan model spesifik untuk Safety & PPE Violation (Computer Vision). Ada masukan soal dataset yang bagus untuk ini?

#ReactJS #DataAnalytics #ComputerVision #Dashboard #Mining

### English Version
**Title:** Turning video pixels into business metrics
**Caption:**
Milestone v0.1 of MineTrack AI is officially live! 🚀

After building the Computer Vision layer at the Edge (Week 1) and the Data Pipeline Architecture (Week 2), this week I completed the final piece of the puzzle: the *Analytics Engine & Dashboard*.

One critical design pattern I implemented here is **Stream-Lag Immunity**. 
The system does not calculate heavy equipment "idle time" or "utilization" based on video frames (where lag would corrupt the math). Instead, the backend Analytics Engine purely calculates durations based on absolute timestamps from the event logs emitted by the Edge.

As a result, mining managers now have an interactive React-based dashboard to monitor unit performance, abstracting away the complex AI pipeline running behind the scenes.

Next month, I'll be moving into Phase 2: Adding a specific model for Safety & PPE Violation Detection. Any recommendations for robust datasets on this?

#ReactJS #DataEngineering #ComputerVision #Analytics #MiningTech

---

## 🦺 Minggu 4: Multi-Model Architecture (PPE Detector)

### 💡 Cara Pembuatan Aset Visual
Upload video **`data/output/ppe_demo.mp4`** (video yang kita render sebelumnya, menampilkan kotak hijau jika APD dipakai dan abu-abu untuk box orang).
- *(Opsional)* Jika kamu punya screenshot kode `PPEDetector.py` yang meng-inherit `BaseDetector`, jadikan itu gambar kedua dalam post (Carousel).

### Versi Bahasa Indonesia
**Judul:** Kenapa kita tidak menggabungkan dua tugas AI ke dalam satu model besar?
**Caption:**
Memulai Fase 2 MineTrack AI: *Smart Safety Monitoring*. 🚨

Dalam sistem Computer Vision, ada godaan untuk membuat satu model "Omnipotent" YOLOv8 yang mendeteksi ekskavator raksasa *sekaligus* mendeteksi helm dan rompi pekerja kecil dari kejauhan. **Ini adalah jebakan (antipattern).**

Minggu ini saya merancang arsitektur **Multi-Model Pipeline** dengan *Decoupled Architecture*:
1. Model Utama (Vehicle/Person Detector) mencari di mana pekerja berada.
2. Sistem melakukan *Crop* pada gambar pekerja tersebut.
3. Model Kedua (PPE Detector khusus) memeriksa crop tersebut untuk mendeteksi helm dan rompi pengaman.

Keuntungannya? Model kendaraan tidak mengalami degradasi akurasi karena "dataset overload". Jika suatu saat kita ingin mengganti vendor model PPE, kita hanya perlu menukar implementasi di kelas `BaseDetector` tanpa menyentuh *pipeline tracking* kendaraan. Membangun sistem bukan cuma soal akurasi model, tapi juga *maintainability*.

#ComputerVision #SystemDesign #MachineLearning #YOLOv8 #AIforIndustry

### English Version
**Title:** Why you shouldn't merge two AI tasks into one giant model
**Caption:**
Kicking off Phase 2 of MineTrack AI: *Smart Safety Monitoring*. 🚨

In Computer Vision, it’s tempting to train a single "Omnipotent" YOLOv8 model that detects massive excavators *and* tiny worker helmets from a distance. **This is a known trap (antipattern).**

This week, I designed a **Multi-Model Pipeline** using a *Decoupled Architecture*:
1. The Primary Model (Vehicle/Person Detector) locates the workers.
2. The system dynamically crops the worker's image.
3. The Secondary Model (Specialized PPE Detector) examines the cropped image for helmets and safety vests.

The benefits? The vehicle model avoids classification degradation from "dataset overload". If we ever need to swap the PPE model vendor, we just swap the `BaseDetector` implementation without touching the vehicle tracking pipeline. Building systems isn't just about model accuracy; it's about *maintainability*.

#ComputerVision #SystemArchitecture #SoftwareEngineering #YOLOv8 #AI

---

## 🛑 Minggu 5: Alert Pipeline & Cooldown Logic

### 💡 Cara Pembuatan Aset Visual
Gunakan **Screen Recording (Split Screen)**:
- **Terminal Kiri:** Jalankan inference. Sorot saat muncul teks merah `🚨 [VIOLATION] no_helmet - person-1 -> snapshot: 2026...jpg`.
- **Layar Kanan:** Buka folder `data/output/snapshots`. Tunjukkan bagaimana file gambar bukti secara otomatis terbuat (ter-crop) di dalam folder persis saat log pelanggaran muncul di kiri.

### Versi Bahasa Indonesia
**Judul:** Mencegah sistem peringatan AI menjadi "Spam"
**Caption:**
Progres Minggu 5 MineTrack AI: Menyempurnakan Pipeline Alert Pelanggaran APD.

Sebuah masalah klasik saat mendeploy Computer Vision ke CCTV adalah: Jika seseorang melepas helm selama 10 detik, sistem akan mencatat 300 pelanggaran (pada 30 FPS). Operator akan mengabaikan sistem yang "cerewet" dan penuh spam.

Untuk mengatasi ini, saya mengimplementasikan logika **Event Cooldown & Snapshotting** di *Edge Device*:
1. Saat pelanggaran (misal: `no_helmet`) terdeteksi, AI menyimpan *frame* saat itu sebagai bukti (Snapshot).
2. Sistem menembakkan event peringatan (Alert) ke database terpusat.
3. Algoritma Cooldown "membungkam" peringatan untuk orang yang *sama* pada pelanggaran yang *sama* selama *N* detik ke depan.

Sistem tidak hanya menjadi cerdas mendeteksi, tetapi juga memiliki **empati** terhadap operator manusia yang akan menerima notifikasinya.

#AI #DataEngineering #EdgeComputing #Python #MiningSafety

### English Version
**Title:** Preventing AI alert systems from becoming "Spam"
**Caption:**
Week 5 progress on MineTrack AI: Perfecting the PPE Violation Alert Pipeline.

A classic problem when deploying Computer Vision to CCTVs: If someone takes off their helmet for 10 seconds, the system logs 300 violations (at 30 FPS). Operators quickly develop alert fatigue and ignore spammy systems.

To solve this, I implemented an **Event Cooldown & Snapshotting** logic directly at the *Edge Device*:
1. When a violation (e.g., `no_helmet`) is detected, the AI saves the exact frame as visual proof (Snapshot).
2. The system emits an alert event to the centralized database.
3. The Cooldown algorithm "silences" subsequent alerts for the *same* person and the *same* violation type for the next *N* seconds.

The system is not only smart enough to detect, but also demonstrates **empathy** towards the human operators receiving the notifications.

#AI #Backend #EdgeComputing #PythonProgramming #SoftwareArchitecture

---

## 🎛️ Minggu 6 (Checkpoint v0.2): Smart Safety Dashboard

### 💡 Cara Pembuatan Aset Visual
Screen recording (±1 menit) dari Dashboard React: mulai di tab `Fleet Tracking`, pindah ke tab `Smart Safety`, sorot KPI **Total Pelanggaran (8)** dan **Pie Chart** (no_helmet vs no_vest), lalu klik ikon *Snapshot* di tabel → browser membuka frame asli hasil crop sistem.

> **Catatan kejujuran (penting untuk interview):** 8 pelanggaran + snapshot di demo ini adalah **murni output sistem**, bukan data suntikan/foto editan. Pipeline dijalankan pada klip berisi orang yang memang tidak memakai APD, model PPE mendeteksinya secara asli (confidence 0.50–0.83), dan tiap snapshot adalah frame nyata yang di-crop & disimpan oleh `cv2.imwrite` di edge. Kalau ditanya recruiter, ini jawaban yang jujur & kuat.

### Versi Bahasa Indonesia
**Judul:** Menyajikan Data Pelanggaran K3 secara *Real-Time* (Checkpoint v0.2)
**Caption:**
Checkpoint v0.2 MineTrack AI resmi rampung! Fitur *Smart Safety Monitoring* kini sudah menyatu menjadi sebuah produk yang bisa didemokan (*End-to-End*).

Melanjutkan perombakan *Computer Vision* dan *Pipeline Database* dari minggu-minggu sebelumnya, saya akhirnya menyatukan semuanya ke dalam *Tab Safety* di React Dashboard.
Apa saja yang terjadi di balik layar UI ini?
- **Agregasi On-The-Fly:** API Endpoint mengkalkulasi ulang rasio jenis pelanggaran (*Pie Chart*) secara efisien tanpa membebani browser.
- **Auditable Proof:** Tidak sekadar angka, setiap baris laporan pelanggaran memiliki tautan ke file *Snapshot* (bukti gambar yang di-crop & disimpan oleh sistem Edge), sehingga petugas K3 memiliki alat verifikasi objektif.

Di demo ini, sistem menangkap **8 pelanggaran nyata** (helm & rompi) dari satu klip, masing-masing dengan snapshot frame aslinya — bukan angka rekayasa, murni hasil deteksi model dengan confidence 0.50–0.83.

Saya sangat puas dengan bagaimana keputusan *Decoupled Architecture* sejak Minggu 4 membuat fase integrasi frontend ini berjalan tanpa satu pun perombakan besar di sistem dasarnya.

Fase berikutnya (Minggu 7): Analitik berbasis *Rule-based Heuristics* untuk *Cycle Time* alat berat!

#Frontend #ReactJS #DataVisualization #ComputerVision #ProductDevelopment

### English Version
**Title:** Serving HSE Violation Data in *Real-Time* (Checkpoint v0.2)
**Caption:**
Checkpoint v0.2 of MineTrack AI is officially done! The *Smart Safety Monitoring* feature is now fully integrated into a demo-ready (*End-to-End*) product.

Building upon the *Computer Vision* overhaul and *Database Pipelines* from previous weeks, I finally brought everything together in the *Safety Tab* of the React Dashboard.
What's happening behind the UI?
- **On-The-Fly Aggregation:** The API Endpoint efficiently recalculates the violation ratio (*Pie Chart*) without overloading the client's browser.
- **Auditable Proof:** More than just numbers, every violation row links directly to a *Snapshot* file (a real frame cropped & saved by the Edge system), empowering HSE officers with an objective verification tool.

In this demo, the system captured **8 real violations** (helmet & vest) from a single clip, each with its own source-frame snapshot — not fabricated numbers, but genuine model detections at 0.50–0.83 confidence.

I’m thrilled to see how the *Decoupled Architecture* decisions made back in Week 4 allowed this frontend integration phase to proceed smoothly without any major refactoring of the base system.

Next Phase (Week 7): *Rule-based Heuristics* analytics for heavy equipment *Cycle Time*!

#Frontend #ReactJS #WebDevelopment #DataEngineering #AI

---

## ⚙️ Minggu 7: Rule-Based First — Kapan Deep Learning JUSTRU Bukan Jawaban

### 💡 Cara Pembuatan Aset Visual
Karena minggu ini fokus pada logika (bukan UI), aset terbaiknya adalah **screenshot output test**:
1. Jalankan `pytest services/edge-inference/tests/test_phase_classifier.py -v -s`.
2. Screenshot terminal yang menampilkan `5 passed` + baris urutan fase: `['idle', 'idle', ... 'digging', 'swing', 'dumping', 'swing', ... 'idle']`.
3. *(Opsional)* Screenshot potongan `config/phase_rules.yaml` sebagai gambar kedua (carousel) untuk menunjukkan pendekatan config-driven.

### Versi Bahasa Indonesia
**Judul:** Kapan seorang AI Engineer sengaja TIDAK memakai Deep Learning?
**Caption:**
Progres Minggu 7 MineTrack AI: Cycle Time Analytics untuk ekskavator. Dan minggu ini saya membuat keputusan yang mungkin terdengar kontra-intuitif untuk sebuah "proyek AI": saya TIDAK melatih model deep learning.

Tugasnya: mengklasifikasikan fase kerja ekskavator (menggali → mengayun → menuang → diam) untuk menghitung cycle time. Godaannya besar untuk langsung melatih CNN. Tapi saya berhenti dan bertanya: apakah masalah ini benar-benar butuh deep learning?

Jawabannya: belum. Saya membangun **rule-based classifier** yang membaca dinamika bounding box:
- Overlap tinggi dengan truk → fase "dumping".
- Pergerakan cepat + perubahan rasio bbox → fase "swing".
- Gerakan kecil di tempat → "digging". Diam → "idle".

Semua ambang saya taruh di file config (`phase_rules.yaml`), bukan di-hardcode, sehingga bisa dituning tanpa menyentuh kode. Logikanya saya verifikasi lewat unit test yang mensimulasikan satu siklus penuh — hasilnya urutan fase yang masuk akal, lolos 5/5 test.

Kenapa ini penting? Karena rekayasa yang baik adalah soal memilih *tool paling sederhana yang menyelesaikan masalah*. Deep learning punya jalur upgrade yang jelas jika heuristik nanti mentok — tapi memulainya dari rule-based menghemat waktu, mudah di-debug, dan tidak butuh dataset berlabel.

Satu catatan kejujuran: verifikasi penuh pada video ekskavator nyata masih menunggu model deteksi domain-specific (itu roadmap pasca-MVP). Mesin logikanya sudah siap & teruji — tinggal dicolok saat modelnya ada. Saya lebih memilih mendokumentasikan batasan ini secara terbuka daripada meng-overclaim.

Kapan pengalaman kalian "menahan diri" dari solusi kompleks ternyata jadi keputusan terbaik?

#AI #MachineLearning #SoftwareEngineering #SystemDesign #Pragmatism

### English Version
**Title:** When does an AI Engineer deliberately AVOID Deep Learning?
**Caption:**
Week 7 progress on MineTrack AI: Cycle Time Analytics for excavators. And this week I made a decision that might sound counter-intuitive for an "AI project": I did NOT train a deep learning model.

The task: classify an excavator's work phases (digging → swing → dumping → idle) to compute cycle time. The temptation to immediately train a CNN was strong. But I paused and asked: does this problem actually need deep learning?

The answer: not yet. I built a **rule-based classifier** that reads bounding-box dynamics:
- High overlap with a truck → "dumping" phase.
- Fast movement + bbox aspect-ratio change → "swing" phase.
- Small in-place motion → "digging". Stationary → "idle".

Every threshold lives in a config file (`phase_rules.yaml`), not hardcoded, so it can be tuned without touching code. I verified the logic with unit tests simulating a full work cycle — producing a sensible phase sequence, passing 5/5 tests.

Why does this matter? Because good engineering is about picking the *simplest tool that solves the problem*. Deep learning has a clear upgrade path if the heuristics later hit a wall — but starting rule-based saves time, is easy to debug, and requires zero labeled data.

One honest note: full verification on real excavator footage still awaits a domain-specific detection model (that's post-MVP roadmap). The logic engine is ready and tested — it just plugs in once the model exists. I'd rather document this limitation openly than overclaim.

When has "holding back" from a complex solution turned out to be your best call?

#AI #MachineLearning #SoftwareEngineering #SystemArchitecture #Pragmatism

---

## 📐 Minggu 8: Menghitung Cycle Time — Kenapa Timestamp Log Mengalahkan Frame Video

### 💡 Cara Pembuatan Aset Visual
Upload video **`data/output/phase_demo.mp4`** — ekskavator asli dengan kotak berwarna yang berubah sesuai fase kerja (oranye=digging, biru=swing, hijau=dumping, abu=idle).
- *(Opsional, carousel)* Gambar kedua: screenshot response `GET /cycles` (JSON) yang menampilkan breakdown `digging + swing + dumping = total`, sebagai bukti pipeline berujung ke data terstruktur.

### Versi Bahasa Indonesia
**Judul:** Kesalahan fatal menghitung durasi dari video (dan cara menghindarinya)
**Caption:**
Progres Minggu 8 MineTrack AI: Menghitung *cycle time* ekskavator (gali → ayun → tuang) secara otomatis.

Ada satu jebakan halus yang sering menjatuhkan sistem video analytics: menghitung durasi dari **jumlah frame**. Logikanya kelihatan masuk akal — "kalau fase digging berlangsung 750 frame di 30 FPS, berarti 25 detik", kan? **Salah.** Di dunia nyata, edge device sering *drop frame* saat CPU sibuk atau koneksi tersendat. Kalau 200 frame hilang, perhitunganmu langsung cacat, dan manajer tambang mengambil keputusan dari angka yang bohong.

Solusi yang saya terapkan: **durasi SELALU dihitung dari timestamp absolut di event log, bukan dari posisi frame.** 
- Edge device hanya mengirim event `phase_started` / `phase_ended` beserta stempel waktunya.
- Backend menghitung durasi = `ts(ended) − ts(started)`.
- Frame boleh drop, stream boleh nge-lag — angka cycle time tetap akurat karena bersandar pada waktu, bukan piksel.

Hasilnya: satu siklus ekskavator terurai jadi `digging + swing + dumping = total cycle`, tersimpan sebagai data yang bisa diaudit. Siklus yang tak lengkap (mis. ekskavator hilang dari frame sebelum menuang) otomatis dibuang — statistik hanya dari siklus utuh.

Bonus cerita minggu ini: agar bisa memverifikasi ini dengan data ekskavator SUNGGUHAN (bukan sekadar unit test), saya melatih detektor alat berat sendiri dari dataset publik berlisensi CC0. Deteksi → tracking → klasifikasi fase → agregasi cycle, semuanya jalan end-to-end di video nyata (lihat demo).

Prinsip lama yang selalu relevan: **jangan biarkan lapisan transport yang rapuh mengkorupsi data bisnismu.**

#DataEngineering #ComputerVision #SystemDesign #EdgeComputing #Mining

### English Version
**Title:** The fatal mistake of measuring duration from video (and how to avoid it)
**Caption:**
Week 8 progress on MineTrack AI: automatically computing excavator *cycle time* (dig → swing → dump).

There's a subtle trap that sinks many video-analytics systems: computing duration from **frame counts**. It looks reasonable — "if the digging phase lasted 750 frames at 30 FPS, that's 25 seconds," right? **Wrong.** In the real world, edge devices drop frames when the CPU is busy or the connection stutters. Lose 200 frames and your math is instantly corrupted — and a mine manager makes decisions based on a lie.

The fix I implemented: **duration is ALWAYS computed from absolute timestamps in the event log, never from frame position.**
- The edge device only emits `phase_started` / `phase_ended` events with their timestamps.
- The backend computes duration = `ts(ended) − ts(started)`.
- Frames can drop, the stream can lag — the cycle-time numbers stay accurate because they rest on time, not pixels.

The result: one excavator cycle decomposes into `digging + swing + dumping = total cycle`, stored as auditable data. Incomplete cycles (e.g. the excavator leaves the frame before dumping) are automatically discarded — statistics come only from complete cycles.

Bonus story this week: to verify this with REAL excavator data (not just unit tests), I trained my own heavy-equipment detector from a CC0-licensed public dataset. Detection → tracking → phase classification → cycle aggregation, all running end-to-end on real footage (see demo).

An old principle that never gets old: **never let a fragile transport layer corrupt your business data.**

#DataEngineering #ComputerVision #SystemArchitecture #EdgeComputing #AI

---

## 🏭 Minggu 9 (Checkpoint v0.3): Cycle Time & Productivity Dashboard

### 💡 Cara Pembuatan Aset Visual
Gunakan **Screen Recording (1 Menit)** dari UI React yang sedang berjalan:
1. Mulai dari Tab `Smart Safety` lalu klik pindah ke Tab `Productivity`.
2. Tunjukkan **Sidebar Heavy Equipments**, sorot badge merah indikator Anomali di unit tertentu.
3. Sorot **KPI Card (Total Cycles, Average Cycle Time, Anomalies Detected)**.
4. Geser kursor di sepanjang grafik *Line Chart (Cycle Time Trend)* untuk menunjukkan *Tooltip* Interaktif.
5. Gulir pelan-pelan pada *Phase Breakdown Log Table* untuk memperlihatkan durasi detik per fase (Digging, Swing, Dumping).

### Versi Bahasa Indonesia
**Judul:** Bagaimana Computer Vision menemukan anomali operasional tambang tanpa sensor perangkat keras
**Caption:**
Checkpoint v0.3 MineTrack AI berhasil dicapai! 🚜
Minggu ini saya meluncurkan Tab "Productivity" untuk menghitung *Cycle Time* Ekskavator secara *End-to-End*.

Di industri pertambangan, efisiensi adalah segalanya. Manajer perlu tahu berapa lama waktu yang dibutuhkan sebuah ekskavator untuk menyelesaikan satu siklus penuh: **Menggali (Digging) → Mengayun (Swing) → Menuang ke Truk (Dumping)**. 

Banyak perusahaan memasang sensor IoT mahal di setiap mesin untuk melacak ini. Pendekatan saya? Menggunakan Computer Vision murni untuk membaca dinamika *Bounding Box* dari kamera yang sudah ada (CCTV/Drone). 

Melalui mesin *Heuristics Phase Classifier* yang saya kembangkan sebelumnya, data mentah video diubah menjadi baris-baris database operasional.
Dashboard ini langsung menarik data tersebut untuk menyajikan:
1. *Line Chart* Tren Waktu Siklus.
2. Deteksi Anomali Otomatis (titik merah menyala jika satu siklus memakan waktu 1.5x lebih lama dari rata-rata).

Fitur UI ini menunjukkan peralihan platform MineTrack AI dari yang sekadar alat pemantau (*Monitoring*) menjadi sistem Intelijen Operasional (*Intelligence*).

Satu fase tersisa menuju v1.0: Mengintegrasikan **LLM (LangChain SQL Agent)** agar supervisor bisa berinteraksi dan mengkueri data ini menggunakan *Natural Language*!

#Productivity #DataAnalytics #ComputerVision #ReactJS #MiningEquipment #AI

### English Version
**Title:** How Computer Vision spots mining operational anomalies without hardware sensors
**Caption:**
Checkpoint v0.3 of MineTrack AI is successfully deployed! 🚜
This week I rolled out the "Productivity" Tab to compute Excavator *Cycle Times* End-to-End.

In the mining industry, efficiency is everything. Managers need to know exactly how long it takes an excavator to complete a full working cycle: **Digging → Swing → Dumping (Loading the truck)**. 

Many companies install expensive IoT sensors inside every piece of machinery to track this. My approach? Using pure Computer Vision to interpret *Bounding Box* dynamics from existing cameras (CCTV/Drone).

Using the *Heuristics Phase Classifier* engine I built previously, raw video data is transformed into structured operational database rows. 
The Dashboard then fetches this data to visualize:
1. Cycle Time Trend *Line Charts*.
2. Automated Anomaly Detection (the dot turns red if a cycle takes 1.5x longer than the excavator's historical average).

This UI leap highlights MineTrack AI's transition from a mere *Monitoring* tool into a full-fledged Operational *Intelligence* system.

Only one phase left until v1.0: Integrating an **LLM (LangChain SQL Agent)** so supervisors can interact with and query this data using *Natural Language*!

#Productivity #BusinessIntelligence #ComputerVision #Frontend #ReactJS #AI

---

## 🤖 Minggu 12 (Rilis v1.0): Menyulap Database SQL menjadi Asisten AI

### 💡 Cara Pembuatan Aset Visual
Gunakan **Screen Recording (1 Menit)** dari UI React yang sedang berjalan:
1. Pastikan kamu sudah mengatur `OPENAI_API_KEY` pada file `.env` sistemmu.
2. Buka Tab `Ask AI`.
3. Rekam saat kamu mengetikkan sebuah kueri natural language (Contoh: *"Coba sebutkan ada berapa total pelanggaran safety vest hari ini?"* atau *"Excavator mana yang rata-rata waktu loading-nya paling lama?"*).
4. Tekan "Kirim" dan perlihatkan animasi *loading/berpikir*.
5. Tunjukkan hasil *output*-nya di layar, di mana *Agent* menjawab dalam teks baku beserta kotak *SQL Query* aktual yang ia hasilkan di balik layar.

### Versi Bahasa Indonesia
**Judul:** Berhenti memaksa Manajer untuk belajar SQL (Atau membaca Dashboard rumit)
**Caption:**
Hari ini, saya resmi merilis v1.0 dari portofolio MineTrack AI! 🚀

Tantangan terbesar dalam rekayasa data (*Data Engineering*) bukanlah "Bagaimana cara kita mengumpulkan data yang banyak?", melainkan "Siapa yang akan membaca data ini?". Supervisor di lapangan (HSE Officer / Site Manager) tidak punya waktu untuk menggali *log* atau mempelajari *query* SQL untuk mendapatkan satu *insight*.

Jadi, sebagai penutup dari proyek ini, saya mengintegrasikan **LangChain SQL Agent (LLM)** ke dalam platform.
Alih-alih menavigasi dasbor untuk mencari tahu "Siapa ekskavator paling lambat hari ini?", manajer cukup mengetikkannya seperti melakukan percakapan via WhatsApp. Di balik layar, LLM akan:
1. Menganalisis *schema* database operasional.
2. Merumuskan kueri SQL mandiri.
3. Mengembalikan jawaban angka yang akurat, dengan *guardrail* kuat: Jika tidak ada data, ia akan berkata jujur ketimbang berhalusinasi (*Zero Extrapolation*).

Yang paling penting, saya membangun fitur ini pada **Layanan Microservice Terpisah (Decoupled)** di tier Cloud. Jika suatu saat server AI (*Langchain*) ini macet, sistem *Computer Vision Edge* di lapangan akan tetap mencatat data tanpa gangguan sedikit pun. 

Ternyata, kecerdasan buatan (*AI*) yang baik bukan hanya tentang seberapa akurat modelnya, tapi seberapa **terjangkau** teknologinya untuk pengguna non-teknis.

#LLM #LangChain #ArtificialIntelligence #SoftwareEngineering #DataAnalytics #OpenAI

### English Version
**Title:** Stop forcing Managers to learn SQL (Or read complex dashboards)
**Caption:**
Today, I am officially releasing v1.0 of my portfolio project, MineTrack AI! 🚀

The biggest challenge in Data Engineering isn't "How do we collect massive amounts of data?", but rather "Who is actually going to read this?". Field supervisors (HSE Officers / Site Managers) do not have the time to dig through logs or learn SQL queries just to extract a single business insight.

So, as the finishing touch to this project, I integrated a **LangChain SQL Agent (LLM)** into the platform.
Instead of navigating a dashboard to figure out "Which excavator was the slowest today?", a manager can just type the question like a WhatsApp message. Under the hood, the LLM will:
1. Analyze the operational database schema.
2. Formulate an autonomous SQL query.
3. Return accurate numerical answers, fortified by strong *guardrails*: If the data isn’t there, it truthfully says so instead of hallucinating (*Zero Extrapolation*).

Crucially, I built this feature as a **Decoupled Microservice** on the Cloud tier. If this AI server (*Langchain*) ever crashes, the *Computer Vision Edge* system out in the field will continue logging data completely uninterrupted. 

It turns out, good AI is not just about the accuracy of the model; it’s about making the technology **accessible** to non-technical end users.

#LLM #LangChain #GenAI #SoftwareArchitecture #DataEngineering #OpenAI

---

## 🚀 Minggu [TBD]: Mengukur Kapan Machine Learning Benar-benar Dibutuhkan (Excavator Phase Classifier v2)

### 💡 Cara Pembuatan Aset Visual & Instruksi Demo
Aset yang dibutuhkan adalah **video side-by-side** atau **dua gambar perbandingan** (Rule-based vs ML), serta screenshot evaluasi head-to-head.
1. Pastikan model ONNX ML asli sudah ada di `models/phase_classifier.onnx`.
2. Render video menggunakan rule-based (default):
   `python visualize_phase.py`  *(Output: data/output/phase_demo_rule.mp4)*
3. Render video menggunakan ML Classifier (dengan nilai confidence):
   `USE_ML=1 python visualize_phase.py`  *(Output: data/output/phase_demo_ml.mp4)*
4. Screenshot Terminal: Ambil screenshot dari hasil *Eval Head-to-Head* (`python tools/eval_phase_head_to_head.py`) yang menunjukkan lompatan akurasi dari 37.6% menjadi 79.5% beserta tabel *confusion matrix*-nya. Angka ini menceritakan kompetensi Anda!
5. Upload kedua video (gabungkan side-by-side jika bisa) + Screenshot terminal di LinkedIn (Multiple media).

### Versi Bahasa Indonesia
**Judul:** Kapan kita benar-benar butuh Deep Learning? (Mengukur sebelum membuat)
**Caption:**
Di proyek MineTrack AI, saya bertugas melacak siklus kerja ekskavator (*cycle time analytics*) dari rekaman video. Siklus ini terdiri dari 4 fase: *digging*, *swing*, *dumping*, dan *idle*.

Awalnya, untuk mengejar MVP yang ringan untuk di-*deploy* di Edge device (CPU), saya membangun pengklasifikasi fase berbasis **Heuristik (Rule-based)** murni — memanfaatkan rasio geometri dan irisan (IoU) dengan truk. Murah, cepat, tanpa overhead. Tapi, seberapa bagus akurasinya?

Alih-alih berasumsi, saya mengukurnya:
1. Saya ekstrak ~3.900 crop frame dari tracker, saya bersihkan labelnya (anti *data leakage* dengan *split per-track*), lalu saya benchmark.
2. Hasil Heuristik: Akurasi **37.6%**. Heuristik sangat bagus untuk *dumping* (IoU truk), tapi kesulitan membedakan *swing* dan *digging* dari sekadar koordinat box statis.
3. Ini adalah justifikasi data yang saya butuhkan. Saya kemudian melatih **MobileNetV2** (Fine-tuned, Two-phase training) khusus pada dataset crop tersebut.
4. Hasil ML: Akurasi melompat ke **79.5%** (>2x lipat), dengan trade-off *latency* dari 0.003 ms menjadi 11 ms. Di CPU Edge, 11 ms (>80 FPS) masih sangat masuk akal!

*Lesson learned:* Mulailah dari solusi paling sederhana (Heuristik), ukur secara kuantitatif (*Measure*), dan naiklah ke model Deep Learning hanya ketika data (Cost-Benefit) menjustifikasinya. Bukan karena sekadar tren.

Bukti evaluasi *head-to-head* dan demo pipeline end-to-end bisa dilihat di video & gambar.

#ComputerVision #DeepLearning #ONNX #MachineLearning #MLOps #MineTrackAI

### English Version
**Title:** When do you *actually* need Deep Learning? (Measure before you build)
**Caption:**
In my MineTrack AI project, I needed to track excavator cycle times from video feeds, breaking down operations into 4 phases: *digging*, *swing*, *dumping*, and *idle*.

To build a lightweight MVP suitable for CPU Edge deployment, I initially built a pure **Heuristic (Rule-based)** classifier based on bounding box geometry and Intersection-over-Union (IoU) with haul trucks. It was cheap, fast, and had zero overhead. But how good was it?

Instead of guessing, I measured it:
1. I extracted ~3,900 tracked crops, manually cleaned the labels (ensuring a strict *per-track split* to avoid data leakage), and ran a benchmark.
2. Heuristic result: **37.6%** accuracy. It was great at detecting *dumping* (due to truck IoU) but struggled to differentiate *swing* and *digging* using static coordinates alone.
3. This was the exact data-driven justification I needed. I then trained and fine-tuned a **MobileNetV2** classifier specifically on this crop dataset.
4. ML result: Accuracy jumped to **79.5%** (>2x improvement), with a latency trade-off from 0.003 ms to 11 ms per call. At >80 FPS on a CPU, 11 ms is still highly viable for Edge!

*Lesson learned:* Start with the simplest solution (Heuristics), measure quantitatively, and only escalate to Deep Learning when the cost-benefit data justifies it—not just because it's a trend.

Check out the head-to-head evaluation and end-to-end pipeline demo in the attached media.

#ComputerVision #DeepLearning #ONNX #MachineLearning #MLOps #MineTrackAI

---

## 📅 Log Pengerjaan (28 Juli 2026)
* Aset video demo komparasi berhasil di-render di `data/output/phase_demo_rule.mp4` dan `data/output/phase_demo_ml.mp4`.
* Hasil terminal komparasi divalidasi dan di-screenshot (ML 77.9% vs Rule-based 37.6%).
* Keduanya siap untuk dipublikasikan sebagai materi portfolio.

---

## 🔒 Minggu [TBD]: Privasi Data Maksimal (BI Agent 100% Offline via Local LLM)

### 💡 Cara Pembuatan Aset Visual & Instruksi Demo
Aset yang dibutuhkan adalah **Screen Recording** yang menunjukkan sistem bertanya pada AI dan merespons secara lokal, dibarengi bukti bahwa koneksi internet terputus (opsional).
1. Pastikan Docker *container* Ollama berjalan: `docker compose --profile bi up -d`. Ini akan otomatis mengunduh model *Mistral* atau *Llama-3*.
2. Pastikan file `.env` diisi: `USE_LOCAL_LLM=true` (menghiraukan `GEMINI_API_KEY`).
3. **Screen Recording:**
   - **(0:00 - 0:10):** Buka Dashboard MineTrack AI. Tunjukkan mematikan koneksi internet (Matikan WiFi laptop).
   - **(0:10 - 0:30):** Masuk ke tab "Ask AI" (BI Agent). Ketik pertanyaan *natural language*: "Berapa pelanggaran APD yang terjadi hari ini?".
   - **(0:30 - 0:45):** Perlihatkan terminal *backend* (API/Docker logs) yang merespons lewat `http://ollama:11434` dan memanggil `ChatOllama`.
   - **(0:45 - 1:00):** Tunjukkan teks *Chat UI* berhasil menjawab pertanyaan dengan angka akurat beserta *query SQL* yang digenerasi secara lokal.
4. Upload Video Screen Recording ini di LinkedIn.

### Versi Bahasa Indonesia
**Judul:** Privasi Data Korporat: Menjalankan LLM 100% Offline di Edge Server
**Caption:**
Salah satu pertanyaan terbesar ketika menawarkan solusi Generative AI ke industri (seperti Pertambangan) adalah: *"Apakah data produksi harian kami dikirim ke Cloud eksternal (OpenAI/Google)?"*

Di fase terbaru MineTrack AI, saya menjawabnya dengan arsitektur **Offline-First yang Paripurna**.
Saya memutus ketergantungan *Business Intelligence (BI) Agent* saya dari Cloud API (Gemini/GPT) dan merancang infrastruktur agar dapat menjalankan **Local LLM (Ollama dengan model Mistral / Llama 3)** sepenuhnya di dalam jaringan lokal perusahaan (*On-Premise*).

Tantangan utamanya? **Sizing & Resource Constraint.**
Menjalankan *Text-to-SQL Agent* butuh nalar komputasi yang tinggi. Mengirim model raksasa ke server Edge adalah mustahil. 

*Workaround*-nya:
1. Saya menggunakan **kuantisasi 4-bit (Q4_K_M)** untuk memeras memori. Model yang tadinya memakan >16 GB kini muat di RAM ~5-6 GB.
2. Dengan kebutuhan tersebut, server tambang lokal yang menggunakan GPU *entry-level* seperti RTX 3060/4060 12GB VRAM sudah cukup untuk melakukan *Full Offload* LLM dan memproses instruksi SQL pada kecepatan >40 *tokens per second* (Sangat responsif untuk *real-time chat*).
3. Agen LangChain saya sambungkan ke *container* Docker Ollama lokal. 

Sekarang, manajer operasional dapat mengajukan pertanyaan seperti *"Unit ekskavator mana yang idle terlama?"* — Agent akan men-generate SQL, menarik data analitik dari *Computer Vision tracker*, dan merangkum jawabannya. Semua itu tanpa butuh satu *byte* internet satelit pun. Privasi industri 100% aman. 🔒

Cek demonya saat laptop dimatikan Wi-Finya di bawah ini! 👇

#OfflineFirst #LocalLLM #Ollama #LangChain #DataPrivacy #GenerativeAI #MineTrackAI

### English Version
**Title:** Corporate Data Privacy: Running an LLM 100% Offline on an Edge Server
**Caption:**
One of the biggest concerns when offering Generative AI solutions to heavy industries (like Mining) is: *"Is our daily production data being sent to external Cloud APIs (OpenAI/Google)?"*

In the latest phase of MineTrack AI, I solved this by building an **Ultimate Offline-First Architecture**.
I disconnected my Business Intelligence (BI) Agent from Cloud APIs and reconfigured the infrastructure to run a **Local LLM (Ollama with Mistral / Llama 3)** entirely on the company's local network (*On-Premise*).

The main challenge? **Sizing & Resource Constraints.**
Running a Text-to-SQL Agent requires high computational reasoning. Deploying giant models to Edge servers is practically impossible.

My workaround:
1. I used **4-bit Quantization (Q4_K_M)** to squeeze the memory footprint. A model that originally required >16 GB now comfortably sits in ~5-6 GB of RAM.
2. With this constraint, a local mining server running an entry-level GPU like an RTX 3060/4060 (12GB VRAM) is more than enough to execute a *Full Offload* and process SQL instructions at >40 tokens per second (highly responsive for real-time chat).
3. I wired the LangChain agent straight into the local Ollama Docker container.

Now, site managers can ask questions like *"Which excavator unit was idle the longest?"* — The Agent generates the SQL, pulls analytical data from the Computer Vision tracker, and summarizes the answer. All without needing a single byte of satellite internet. 100% industrial data privacy. 🔒

Check out the demo showing it working with my laptop's Wi-Fi completely turned off! 👇

#OfflineFirst #LocalLLM #Ollama #LangChain #DataPrivacy #GenerativeAI #MineTrackAI

---

## 🚀 Postingan Penutup: Over-engineering vs Praktikalitas (Skalabilitas Database di Edge)

### 💡 Cara Pembuatan Aset Visual & Instruksi Demo
Aset yang dibutuhkan adalah sebuah **diagram perbandingan arsitektur sederhana** (Bisa digambar menggunakan Excalidraw atau fitur *Shapes* bawaan presentasi).
1. **Diagram Kiri (PostgreSQL):** Gambar kotak "Kamera Edge" menuju server dengan tumpukan kotak "API", "Docker", "PostgreSQL Container", "Volume Mount", dengan label di bawahnya: "Berat, Rawan Rusak di Lapangan".
2. **Diagram Kanan (Optimized SQLite):** Gambar kotak "Kamera Edge" menuju server dengan tumpukan "API + SQLite (WAL Mode)", dengan label "Zero-Config, Single File, Kencang".
3. *(Opsional)* Screenshot blok kode dari `services/api/app/database.py` yang memperlihatkan sintaks `PRAGMA journal_mode=WAL;` dan `PRAGMA synchronous=NORMAL;`.
4. Upload gambar-gambar tersebut secara *Carousel* di LinkedIn.

### Versi Bahasa Indonesia
**Judul:** Kapan TIDAK menggunakan PostgreSQL? (Pelajaran Skalabilitas Edge AI)
**Caption:**
Hari ini saya merampungkan tahap akhir proyek MineTrack AI. 
Saat platform sudah bisa mendeteksi fase ekskavator, melacak pelanggaran APD, hingga menjawab via *Local LLM*, ada satu masalah infrastruktur tersisa: **Database Concurrency**.

Awalnya saya menggunakan SQLite karena ini adalah MVP. Namun, ketika beberapa kamera CCTV di area tambang mencoba melakukan *sync event* secara bersamaan, muncul error klasik: `database is locked`.

Insting pertama saya sebagai *Engineer* adalah: *"Oke, saatnya migrasi ke PostgreSQL dan merombak backend ke SQLAlchemy."*

Tapi tunggu. MineTrack AI dirancang berjalan di *Edge Server* (lokasi remote). Mendeploy PostgreSQL berarti menambah satu container lagi, mengurus konfigurasi jaringan lokal, manajemen *volume*, dan menuntut staf IT di lapangan jika terjadi *crash*. Ini membunuh filosofi **Zero-Config**.

Jadi, saya mengambil pendekatan yang lebih cerdas: **Mendorong SQLite ke batas maksimalnya.**
Hanya dengan 4 baris kode SQL, saya mengaktifkan **WAL (Write-Ahead Logging) Mode**:
- `PRAGMA journal_mode=WAL;`
- `PRAGMA synchronous=NORMAL;`

Hasilnya? Proses baca (oleh *Dashboard* / *BI Agent*) dan proses tulis (dari banyak *Edge Device*) kini terjadi secara paralel tanpa saling mengunci. Saya mendapat performa *High-Concurrency* ala PostgreSQL, tapi datanya tetap berupa satu file `.db` yang bisa di-*backup* hanya dengan *copy-paste* oleh staf mana pun.

Mengetahui teknologi apa yang paling canggih itu penting. Tapi mengetahui kapan **tidak** menggunakannya demi kepraktisan bisnis adalah seni dari *Engineering* itu sendiri.

Dengan ini, MineTrack AI v1.0 resmi selesai! 🎉
Cek detail keputusannya di diagram yang saya sertakan.

#SoftwareEngineering #EdgeAI #Database #SQLite #PostgreSQL #SystemArchitecture #TechDebt

### English Version
**Title:** When NOT to use PostgreSQL? (A lesson in Edge AI Scalability)
**Caption:**
Today, I wrapped up the final stage of my MineTrack AI project.
Once the platform was detecting excavator phases, tracking PPE violations, and answering queries via a *Local LLM*, I faced one last infrastructure hurdle: **Database Concurrency**.

I initially built the MVP on SQLite. But when multiple CCTV edge nodes attempted to sync event data simultaneously, the classic `database is locked` error appeared.

My first instinct as an Engineer was: *"Alright, time to migrate to PostgreSQL and rewrite the backend using SQLAlchemy."*

But wait. MineTrack AI is designed for *Edge Servers* in remote mining locations. Deploying PostgreSQL means adding another container, managing local networking, volume states, and requiring on-site IT staff if a crash occurs. It kills the **Zero-Config** philosophy.

So, I took a smarter approach: **Pushing SQLite to its absolute limits.**
With just 4 lines of SQL, I enabled **WAL (Write-Ahead Logging) Mode**:
- `PRAGMA journal_mode=WAL;`
- `PRAGMA synchronous=NORMAL;`

The result? Read operations (Dashboard / BI Agent) and write operations (multiple Edge Devices) now happen in parallel without locking each other out. I achieved PostgreSQL-like *High-Concurrency* performance, but the data remains a single `.db` file that any staff member can back up just by hitting *copy-paste*.

Knowing the most advanced technology is important. But knowing when **not** to use it for the sake of business practicality is the true art of Engineering.

With this, MineTrack AI v1.0 is officially complete! 🎉
Check out the architectural decision in the attached diagrams.

#SoftwareEngineering #EdgeAI #Database #SQLite #PostgreSQL #SystemArchitecture #TechDebt

---

## 🤖 Minggu [TBD]: Berevolusi Menjadi GenAI Hybrid Multi-Agent (RAG + SQL)

### 💡 Cara Pembuatan Aset Visual & Instruksi Demo
Aset yang ideal adalah **Screen Recording** dari UI Chat (Atau tangkapan layar terminal *backend log*) yang membuktikan "Chain of Thought" dari *ReAct Agent*.
1. Pastikan dokumen `data/docs/sop_keselamatan.txt` sudah ada.
2. Jalankan ingestion RAG sekali: `python services/bi-agent/tools/ingest_docs.py` (Pastikan *FAISS index* terbuat).
3. **Skenario Rekaman (Chat UI):**
   - **Pertanyaan 1:** "Berapa rata-rata cycle time excavator hari ini?" (Tunjukkan log *backend* di sebelah kanan bahwa Agent menggunakan `SQL_Database`).
   - **Pertanyaan 2:** "Jika terjadi pelanggaran tidak memakai rompi untuk pertama kali, apa sanksi menurut SOP?" (Tunjukkan log *backend* bahwa Agent memutuskan beralih menggunakan `SOP_Retriever` / RAG).
   - **Pertanyaan 3 (Hybrid):** "Berapa banyak pelanggaran tidak pakai helm bulan ini, dan berapakah denda sanksi administratifnya jika itu pelanggaran kedua?" (Tunjukkan Agent menggunakan *kedua tools* secara berurutan untuk menjawab 1 *prompt*).
4. Upload video atau tangkapan layar log terminal (ReAct *thought process*) tersebut.

### Versi Bahasa Indonesia
**Judul:** Membangun "Karyawan Digital" yang mengerti Angka (SQL) dan Kebijakan (RAG).
**Caption:**
Ini adalah tahap akhir (*masterpiece*) dari pengembangan MineTrack AI saya.

Hingga minggu lalu, sistem saya hanya bisa menjawab pertanyaan kuantitatif dari *Database* seperti: *"Berapa jam ekskavator X menganggur hari ini?"* (Text-to-SQL).
Namun di lapangan, eksekutif atau manajer tidak hanya bicara soal angka. Mereka mengkombinasikannya dengan kebijakan: *"Ada berapa pelanggaran helm hari ini, dan apa sanksi SOP-nya untuk pelanggaran kedua?"*

Oleh karena itu, saya meng- *upgrade* arsitektur agen LLM saya menjadi **Hybrid Multi-Tool ReAct Agent**.
Sekarang, Agen saya dibekali oleh dua alat (*Tools*):
1. **SQLDatabaseToolkit:** Untuk menyisir metrik jutaan data operasional (Structured Data).
2. **SOP Retriever (RAG):** Menggunakan basis data vektor (FAISS lokal) untuk memindai pedoman keselamatan kerja (*Unstructured Data*).

*The magic part?* Agen dibiarkan "berpikir" sendiri untuk memutuskan alat mana yang akan dipakai berdasarkan pertanyaan (*Zero-Shot ReAct*). Dalam beberapa kasus, agen akan menggunakan kedua alat secara bergantian untuk menyatukan sebuah laporan utuh.

Dan hal terbaiknya? Proses Retrieval-Augmented Generation (RAG) ini menggunakan model *embedding* `all-MiniLM-L6-v2` yang 100% berjalan *offline* tanpa memanggil API pihak ketiga mana pun. Industri ekstraktif amat peduli dengan keamanan data operasionalnya.

Saya sangat merekomendasikan siapapun yang belajar GenAI untuk tidak hanya terpaku pada "Chatbot RAG PDF" dasar. Coba gabungkan RAG dan Text-to-SQL dalam satu *Agent*, karena *enterprise* memiliki data terstruktur dan tak terstruktur.

Terima kasih sudah mengikuti seri MineTrack AI! 🚀

#GenAI #LLM #LangChain #RAG #SQL #ArtificialIntelligence #SoftwareEngineering #MineTrackAI

### English Version
**Title:** Building a "Digital Employee" that understands Numbers (SQL) and Policies (RAG).
**Caption:**
This is the final stage (*masterpiece*) of my MineTrack AI development journey.

Until last week, my system could only answer quantitative questions from the Database like: *"How many hours did Excavator X idle today?"* (Text-to-SQL).
However, in the real world, site managers don't just ask for raw numbers. They combine it with policies: *"How many hardhat violations occurred today, and what is the SOP penalty if it's their second offense?"*

To solve this, I upgraded my LLM architecture into a **Hybrid Multi-Tool ReAct Agent**.
Now, my Agent is equipped with two primary Tools:
1. **SQLDatabaseToolkit:** To comb through millions of rows of operational metrics (Structured Data).
2. **SOP Retriever (RAG):** Powered by a local vector database (FAISS) to scan corporate safety manuals and guidelines (Unstructured Data).

*The magic part?* The Agent uses its own "Chain of Thought" to decide which tool to use based on the user's prompt (*Zero-Shot ReAct*). In some complex scenarios, the agent will sequence both tools to synthesize a comprehensive report.

And the best part? This Retrieval-Augmented Generation (RAG) process runs entirely *offline* using the `all-MiniLM-L6-v2` embedding model. It doesn't ping any external APIs. Heavy industries care deeply about operational data security.

I highly recommend anyone learning GenAI to step beyond the basic "PDF RAG Chatbot". Try combining RAG and Text-to-SQL into a single *Multi-Tool Agent*, because real enterprises operate on both structured and unstructured data.

Thank you for following the MineTrack AI series! 🚀

#GenAI #LLM #LangChain #RAG #SQL #ArtificialIntelligence #SoftwareEngineering #MineTrackAI
