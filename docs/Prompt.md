# Prompt Templates — MineTrack AI

> Template siap-pakai untuk memulai sesi kerja dengan Claude Code. Copy-paste, isi bagian `[...]`, dan sesuaikan.

## Template 1 — Mulai Sesi Baru

```
Baca CLAUDE.md, BUILD_LOG.md, dan PRD.md dulu untuk konteks.

Hari ini saya mau kerjain: [deskripsi task singkat]

Ini termasuk fitur Must/Should/Could-have yang mana di PRD.md?
Sebelum mulai coding, kasih saya rencana singkat langkah-langkahnya.
```

## Template 2 — Implementasi Fitur Baru

```
Saya mau implementasi: [nama fitur, mis. "endpoint /videos/{id}/analytics"]

Requirement:
- [requirement 1]
- [requirement 2]

Referensi: dokumentasi_teknis.md bagian [X] untuk skema data yang harus dipakai.
Ikuti style_guide.md untuk konvensi kode.

Setelah selesai, update dokumentasi_teknis.md kalau ada perubahan skema/endpoint.
```

## Template 3 — Debug / Fix Bug

```
Ada bug: [deskripsi bug, screenshot/error log kalau ada]

Expected behavior: [...]
Actual behavior: [...]

Tolong investigasi root cause dulu sebelum langsung fix, jelaskan temuannya ke saya.
```

## Template 4 — Code Review

```
Tolong review kode di [file/folder] dari sisi:
1. Kesesuaian dengan style_guide.md
2. Potensi bug/edge case yang belum ter-handle
3. Kesesuaian dengan Arsitektur.md (apakah ada yang menyimpang dari desain awal)

Kasih saran perbaikan, tidak perlu langsung diubah dulu.
```

## Template 5 — Update Dokumentasi

```
Kita baru selesai kerjain: [ringkasan perubahan]

Tolong:
1. Update BUILD_LOG.md dengan entry baru
2. Cek apakah dokumentasi_teknis.md / Arsitektur.md perlu diperbarui juga
3. Kalau ada keputusan baru yang menyimpang dari rencana awal, catat di BUILD_LOG.md kenapa
```

## Template 6 — Sesi Akhir Minggu (Checkpoint)

```
Ini checkpoint akhir minggu ke-[N] dari rencana di rencana-jangka-panjang.md.

Tolong rangkum:
1. Apa yang sudah selesai dari target minggu ini
2. Apa yang belum/tertunda dan kenapa
3. Apakah timeline masih realistis untuk minggu depan
```
