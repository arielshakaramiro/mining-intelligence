# Style Guide — MineTrack AI

**Versi:** 1.0

## Bagian A — Code Style

### A.1 Python
- Ikuti PEP8, gunakan `ruff` atau `black` untuk auto-format
- Type hints wajib di semua fungsi publik
- Docstring format Google-style
- Naming: `snake_case` untuk fungsi/variabel, `PascalCase` untuk class, `UPPER_CASE` untuk konstanta

### A.2 Struktur Modul
- Satu tanggung jawab per file/modul (single responsibility)
- Modul analytics terpisah dari modul I/O (video reading) dan modul API

### A.3 Git Commit Convention

Gunakan Conventional Commits:
```
feat: tambah endpoint /videos/upload
fix: perbaiki idle detection threshold
docs: update dokumentasi_teknis.md
refactor: pisahkan analytics engine ke modul sendiri
```

### A.4 Testing
- Framework: `pytest`
- Minimal coverage untuk modul analytics (logic paling kritis): 80%

---

## Bagian B — Design Style (Dashboard UI)

### B.1 Tema Visual
Dark industrial/HUD-style — terinspirasi dashboard monitoring alat berat sungguhan, konsisten dengan preferensi dark-mode neon yang biasa dipakai di project Shaka sebelumnya.

### B.2 Palet Warna

| Token | Hex | Penggunaan |
|---|---|---|
| Background primary | `#0D1117` | Base dashboard |
| Background secondary | `#161B22` | Card/panel |
| Accent (amber/caution) | `#F5A623` | Highlight idle/warning |
| Accent (active/success) | `#2ECC71` | Status aktif/bergerak |
| Accent (critical) | `#E74C3C` | Alert kritis |
| Text primary | `#E6EDF3` | Teks utama |
| Text muted | `#8B949E` | Label/caption |

### B.3 Tipografi
- Font: `Inter` atau `IBM Plex Sans` — technical, mudah dibaca di dashboard data-dense
- Heading: semi-bold, hierarki jelas (H1 24px → H4 14px)
- Angka metrik (utilization %, idle time): gunakan tabular numbers agar rapi sejajar

### B.4 Komponen UI
- **Metric card:** angka besar + label + trend indicator kecil
- **Video overlay:** bounding box dengan warna per class, label track ID kecil di pojok box
- **Heatmap:** gradient biru (jarang dilalui) → merah (sering dilalui/macet)
- **Chart:** Recharts, style minimal, grid line tipis/samar

### B.5 Ikonografi
Gunakan `lucide-react` — konsisten dengan konvensi ikon di ekosistem Tailwind/React yang sudah dipakai.
