# Infrastructure — MineTrack AI

**Versi:** 1.1 — selaras scope PRD v2.0 (F1–F6)

## 1. Dev Environment

- **Machine:** MacBook (Apple M1)
- **OS:** macOS
- **Python:** 3.11 (venv)
- **Node:** LTS terbaru (untuk React dashboard)
- **Docker Desktop:** wajib terinstall (Apple Silicon-compatible images)
- **IDE:** VS Code / Cursor dengan Claude Code

> Catatan M1: pastikan image Docker dan dependency (mis. `onnxruntime`, `opencv-python`) punya build arm64-compatible, atau gunakan `--platform linux/amd64` dengan performa lebih lambat via emulation.

## 2. Struktur Docker Compose

```yaml
# docker-compose.yml (ringkasan struktur, bukan final)
services:
  edge-inference:
    build: ./services/edge-inference
    deploy:
      resources:
        limits:
          cpus: "2"
          memory: 2G
    volumes:
      - ./data/videos:/app/videos
      - ./data/output:/app/output

  api:
    build: ./services/api
    ports:
      - "8000:8000"
    depends_on:
      - edge-inference
    volumes:
      - ./data/db:/app/db

  dashboard:
    build: ./services/dashboard
    ports:
      - "3000:3000"
    depends_on:
      - api

  bi-agent:                      # Tier 3 (F6) — aktif via profile "bi" mulai Minggu 10
    build: ./services/bi-agent
    profiles: ["bi"]
    ports:
      - "8100:8100"
    volumes:
      - ./data/db:/app/db:ro     # read-only: guardrail BI agent
```

Resource limit (`cpus`, `memory`) pada service `edge-inference` adalah simulasi constraint hardware edge-class (kira-kira setara device seperti Jetson Orin Nano).

## 3. Environment Variables

| Variable | Service | Deskripsi | Contoh |
|---|---|---|---|
| `MODEL_PATH` | edge-inference | Path model YOLO26 ONNX | `/app/models/yolo26_mining.onnx` |
| `EDGE_ONLINE` | edge-inference | `true`/`false` — simulasi putus sinyal | `true` |
| `IDLE_THRESHOLD_SEC` | edge-inference | Threshold waktu idle (detik) | `10` |
| `IDLE_SPEED_THRESHOLD` | edge-inference | Threshold kecepatan centroid (px/frame) | `2.0` |
| `DB_PATH` | api | Path SQLite file | `/app/db/minetrack.db` |
| `COOLDOWN_S` | api | Cooldown antar violation sama per orang (detik) | `30` |
| `IDLE_GAP_MAX` | api | Idle di bawah ini tidak memutus cycle (detik) | `20` |
| `VITE_API_BASE_URL` | dashboard | Base URL API (prefix `VITE_` wajib agar terbaca Vite) | `http://localhost:8000` |
| `OPENAI_API_KEY` | bi-agent | API key LLM untuk SQL agent (Minggu 10+) | `sk-...` |
| `VITE_BI_AGENT_URL` | dashboard | URL BI Agent untuk tab Ask AI (Minggu 10+) | `http://localhost:8100` |

Disimpan di `.env` — jangan commit ke Git, sudah masuk `.gitignore`. Lihat `.env.example` sebagai referensi lengkap.

## 4. Storage & Data Management

- `data/videos/` — video sample input (tidak di-commit, gunakan `.gitkeep` + link sumber sample)
- `data/output/` — hasil tracking JSON per video
- `data/db/` — file SQLite
- `models/` — model weights (`.pt` dan `.onnx`), gunakan Git LFS jika ukuran besar

## 5. Local Development Workflow

```bash
# 1. Setup Python env
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Setup frontend
cd dashboard && npm install

# 3. Jalankan semua service
docker compose up --build

# 4. Development mode (tanpa Docker, untuk iterasi cepat)
uvicorn api.main:app --reload
npm run dev  # di folder dashboard
```

## 6. Dependency Management

- Backend: `requirements.txt` (pin versi utama: `ultralytics`, `fastapi`, `opencv-python`, `onnxruntime`)
- Frontend: `package.json` (React, Tailwind, Recharts, axios)
- Training model (terpisah dari image produksi): `requirements-train.txt`
