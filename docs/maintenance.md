# Maintenance & Sustainability Plan — MineTrack AI

**Versi:** 1.0

> Tujuan dokumen: memastikan project ini tetap bisa jalan, dipahami, dan dikembangkan 6–12+ bulan ke depan oleh solo maintainer (Shaka) dengan waktu terbatas.

## 1. Prinsip Sustainability untuk Solo Maintainer

1. **Boring technology wins.** Stack inti (FastAPI, React, SQLite, Docker) dipilih karena mature & stabil — jangan ganti demi tren.
2. **Kalau ragu, jangan tambah dependency.** Tiap dependency baru = beban maintenance baru. Tanya dulu: bisa tidak dengan stdlib/yang sudah ada?
3. **Dokumentasikan "kenapa", bukan cuma "apa".** BUILD_LOG.md adalah memori jangka panjang project.
4. **Test adalah asuransi refactor.** Minimal modul analytics (logic paling kritis) harus punya test sebelum diubah.

## 2. Dependency Management Policy

- Semua versi Python **di-pin eksak** (`==`) di requirements — reproducible build kapan pun.
- **Dependabot** membuka PR update bulanan (max 3 PR) — review manual, jangan auto-merge.
- Aturan update: baca changelog → jalankan test lokal → merge. Kalau test gagal dan fix > 30 menit, tunda dan catat di BUILD_LOG.md.
- Update **security patch** selalu diprioritaskan di atas feature update.

## 3. Titik Risiko Teknologi & Mitigasinya

| Risiko | Level | Mitigasi yang sudah diterapkan |
|---|---|---|
| YOLO26 masih baru, ekosistem YOLO cepat berubah | Tinggi | `BaseDetector` abstraction layer — ganti model tanpa sentuh pipeline lain |
| Ultralytics API sering berubah antar versi | Sedang | Versi di-pin; ultralytics hanya di requirements-train (tidak di runtime image) |
| SQLite tidak scalable | Rendah (untuk MVP) | Akses DB dipusatkan di satu modul — migrasi ke PostgreSQL nanti = ganti satu layer |
| Railway/Vercel ubah kebijakan free tier | Sedang | Semua service containerized — portable ke platform mana pun |
| Model weights hilang/korup | Sedang | Simpan backup di Hugging Face Hub / Git LFS, catat versi + hash di BUILD_LOG.md |

## 4. Rutinitas Maintenance

**Tiap sesi kerja:**
- Update BUILD_LOG.md (sudah jadi aturan di CLAUDE.md)
- Commit kecil & sering, Conventional Commits

**Bulanan (~30 menit):**
- Review PR Dependabot
- Jalankan `docker compose up --build` dari clean state — pastikan onboarding path masih jalan
- Cek live demo (Railway/Vercel) masih hidup

**Per milestone (akhir tiap Fase di rencana-jangka-panjang.md):**
- Tag release Git (`v0.1.0`, dst) — snapshot yang pasti jalan
- Review: adakah dependency yang bisa dihapus?

## 5. Definition of "Stable"

Project dianggap stabil jika:
- `docker compose up --build` dari clone baru berhasil tanpa langkah manual tak terdokumentasi
- CI hijau di branch `main`
- Test analytics lulus
- Live demo bisa diakses

## 6. Knowledge Continuity

Kalau project ditinggal 3 bulan (mis. sibuk bootcamp/kerja), jalur re-onboarding:
1. Baca `BUILD_LOG.md` (3 entry teratas)
2. Baca `docs/rencana-jangka-panjang.md` — posisi fase saat ini
3. Jalankan `docker compose up --build` + `pytest` — verifikasi baseline masih jalan
4. Lanjut dari "Next steps" di entry BUILD_LOG terakhir

## 7. Exit Criteria per Teknologi (kapan boleh ganti)

Ganti teknologi hanya jika salah satu terpenuhi:
- Deprecated/tidak di-maintain lagi oleh upstream (>12 bulan tanpa rilis)
- Ada blocker fungsional yang tidak bisa di-workaround
- Kebutuhan Fase berikutnya (rencana-jangka-panjang.md) memang menuntutnya

Keinginan "coba teknologi baru" bukan alasan valid untuk project ini — salurkan itu ke project eksperimen terpisah.
