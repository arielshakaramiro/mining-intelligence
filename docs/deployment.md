# Deployment Guide — MineTrack AI

**Versi:** 1.1 — Target: Demo/Portofolio (bukan production scale) — selaras scope PRD v2.0

## 1. Target Deployment

Karena scope MVP adalah demo portofolio, deployment ditujukan untuk **live demo yang bisa diakses recruiter/reviewer**, bukan untuk skala production mining sungguhan.

| Komponen | Platform |
|---|---|
| Backend API | Railway |
| Frontend Dashboard | Vercel |
| Model weights | Bundled di image, atau Git LFS / Hugging Face Hub |

(Konsisten dengan pola deployment project sebelumnya — HealthLog AI — Railway + Vercel.)

## 2. Backend Deployment (Railway)

1. Push repo backend ke GitHub
2. Connect repo ke Railway, set root directory ke `services/api`
3. Set environment variables (lihat `infrastructure.md` §3)
4. Railway build otomatis dari `Dockerfile`
5. Health check endpoint: `GET /health`

## 3. Frontend Deployment (Vercel)

1. Connect folder `dashboard/` ke Vercel
2. Set `VITE_API_BASE_URL` env var ke URL Railway backend (prefix `VITE_` wajib agar terbaca saat build Vite)
3. Auto-deploy tiap push ke branch `main`

## 3b. BI Agent Deployment (Railway — service kedua, mulai Minggu 10)

1. Tambahkan service kedua di project Railway yang sama, root directory `services/bi-agent`
2. Env vars: path/URL database (read-only) + API key LLM (jangan commit ke repo)
3. Set `VITE_BI_AGENT_URL` di env Vercel agar tab "Ask AI" dashboard menunjuk ke service ini
4. Health check: `GET /health`

> Catatan biaya: service ini boleh di-sleep/scale-to-zero saat tidak dipakai — BI agent tidak menerima ingest, hanya query on-demand.

## 4. Docker Image Build

```bash
docker build -t minetrack-api:latest ./services/api
docker build -t minetrack-edge:latest ./services/edge-inference
docker build -t minetrack-bi:latest ./services/bi-agent   # mulai Minggu 10
```

## 5. CI/CD (opsional — Should-have, bukan Must-have untuk MVP)

GitHub Actions sederhana: lint + test on push, auto-deploy on merge ke `main`. Detail workflow ditambahkan di `.github/workflows/ci.yml` saat implementasi.

## 6. Environment per Stage

| Stage | Tujuan |
|---|---|
| `local` | Development harian |
| `demo` | Live link untuk portofolio (Railway/Vercel) |

Tidak ada stage `staging`/`production` skala mining sungguhan di MVP ini — lihat `rencana-jangka-panjang.md` untuk kapan itu relevan.

## 7. Demo Presentation Checklist

- [ ] Live link dashboard aktif & stabil
- [ ] Sample video preloaded (tidak bergantung upload user saat demo)
- [ ] Video walkthrough (1–2 menit) di-embed di README
- [ ] Fallback: screenshot/GIF jika live demo down
- [ ] README menjelaskan batasan simulasi (lihat `Arsitektur.md` §7) agar tidak overclaim

## 8. Rollback Plan

Railway & Vercel keduanya support rollback ke deployment sebelumnya lewat dashboard masing-masing satu klik — cukup untuk kebutuhan demo, tidak perlu strategi blue-green kompleks di MVP ini.
