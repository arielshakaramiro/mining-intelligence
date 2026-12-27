<div align="center">

<img src="docs/readme/header.svg" width="100%" alt="MineTrack AI: see the equipment, time every cycle, ask your data">

<p>
  <a href="https://cdn.jsdelivr.net/gh/arielshakaramiro/mining-intelligence@e23b4290a6f5a749b0d9b1d16bd2f1dee5d709c4/docs/media/minetrack-demo.mp4"><img src="docs/readme/button-demo.svg" height="48" alt="Watch the demo (0:48)"></a>&nbsp;&nbsp;
  <a href="https://minetrack-replay.vercel.app"><img src="docs/readme/button-live.svg" height="48" alt="Open the live demo"></a>
</p>

[![CI](https://github.com/arielshakaramiro/mining-intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/arielshakaramiro/mining-intelligence/actions/workflows/ci.yml)
[![YOLO](https://img.shields.io/badge/Ultralytics_YOLO-05222a)](https://docs.ultralytics.com)
[![FastAPI](https://img.shields.io/badge/FastAPI-05222a?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-05222a?logo=react&logoColor=white)](https://react.dev)
[![SQLite](https://img.shields.io/badge/SQLite-05222a?logo=sqlite&logoColor=white)](https://sqlite.org)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-05222a)](LICENSE)

</div>

<br>

<a href="https://cdn.jsdelivr.net/gh/arielshakaramiro/mining-intelligence@e23b4290a6f5a749b0d9b1d16bd2f1dee5d709c4/docs/media/minetrack-demo.mp4"><img src="docs/readme/demo-loop.webp" width="100%" alt="Animated preview of MineTrack AI: equipment detection, a cursor moving through the dashboard and a question answered in the chat"></a>

<p align="center"><sub>Silent preview. Click it, or the demo button, to watch with sound. Shift data is simulated. Sample footage: KEmel49, R a mueller (<a href="https://commons.wikimedia.org">Wikimedia Commons</a>, CC BY-SA 4.0); boxes and labels added by the model.</sub></p>

## What you can do

<table>
<tr>
<td width="50%" valign="top">
<img src="docs/readme/card-detect.jpg" alt="Excavator and dump trucks with detection boxes">
<h3>Detect heavy equipment</h3>
Run the model on a photo or video in your browser. The file is not uploaded.
</td>
<td width="50%" valign="top">
<img src="docs/readme/card-cycles.jpg" alt="Excavator cycle timeline">
<h3>Time every cycle</h3>
Digging, swing and dumping per excavator, with unusually slow cycles flagged.
</td>
</tr>
<tr>
<td width="50%" valign="top">
<img src="docs/readme/card-safety.jpg" alt="Safety violation log">
<h3>Review safety gaps</h3>
Helmet and vest violations with time, person and camera.
</td>
<td width="50%" valign="top">
<img src="docs/readme/card-ask.jpg" alt="Questions answered with tables">
<h3>Ask your data</h3>
Plain-language questions become read-only SQL you can inspect.
</td>
</tr>
</table>

The dashboard also shows utilisation, idle time and dwell time per zone, computed from event timestamps. The web demo works in English and Bahasa Indonesia.

> [!NOTE]
> This is a portfolio MVP, not a system running at a mine. The web demo replays one **simulated** shift, and the edge-to-cloud setup is simulated with Docker resource limits ([details](docs/Arsitektur.md)).

## How it works

```mermaid
flowchart LR
  V[Video] --> E[edge-inference<br/>detection, tracker, PPE, phase]
  E -- events --> A[api<br/>FastAPI + SQLite]
  A --> D[React dashboard]
  A --> B[bi-agent<br/>read-only SQL + SOP]
  B --> L[Gemini or Ollama]
```

| | Web | Local (Docker) |
|---|---|---|
| Dashboard | Replay of one simulated shift | Results from your own videos |
| Detection | In the browser | Edge pipeline: detection, tracking, PPE, phase |
| Ask your data | Groq or Gemini | Gemini, or a local model through Ollama |
| Code | [`demo/`](demo/README.md) | `services/` |

## Models and limits

- Heavy equipment: YOLOv8n trained on the Alberta Construction Image Dataset (ACID), 10 classes. People and trucks in the local pipeline: YOLO26n. Tracking: a custom centroid-based SORT.
- **No accuracy figures are published.** A quick check on 7 public photos gave 5 correct, 1 missed dump truck and 1 bulldozer read as a wheel loader. That is not a measurement.
- Uploading video from the local dashboard does not work in Docker; use the `edge-inference` service.
- The Ollama path has not been tested in Docker.
- The edge offline buffer is kept in memory and is lost if the process stops.

## For developers

<details>
<summary><b>Run it</b></summary>

```bash
cp .env.example .env
docker compose up --build              # dashboard http://localhost:3000, API http://localhost:8000/docs
docker compose --profile bi up --build # adds the BI agent (http://localhost:8100/docs)
```

Model weights for the local pipeline and videos are not in the repo; put them in `models/` and `data/videos/`. For a local LLM, pull it once: `docker compose --profile bi exec ollama ollama pull mistral`.

</details>

<details>
<summary><b>Tests</b></summary>

```bash
cd services/api && python -m pytest tests/
cd services/bi-agent && python -m pytest tests/
cd demo/api && pip install -r requirements.txt && python -m pytest tests/
cd demo/web && npm ci && npm test && npm run build
```

</details>

<details>
<summary><b>Documents (in Indonesian)</b></summary>

| File | Contents |
|---|---|
| [`docs/PRD.md`](docs/PRD.md) | Product requirements |
| [`docs/Arsitektur.md`](docs/Arsitektur.md) | System design, event schema, trade-offs |
| [`docs/dokumentasi_teknis.md`](docs/dokumentasi_teknis.md) | API, data schema, analytics formulas |
| [`MILESTONES.md`](MILESTONES.md) | 12-week roadmap |
| [`BUILD_LOG.md`](BUILD_LOG.md) | Progress and decisions |

</details>

## License

[AGPL-3.0](LICENSE), following the Ultralytics YOLO license used to train the model.

---

<div align="center">Built by <a href="https://github.com/arielshakaramiro">Muhammad Ariel Shakaramiro</a></div>
