"""FastAPI backend MineTrack AI.

Endpoint lengkap: docs/dokumentasi_teknis.md §1-2.
"""
import json
import sqlite3
import os
from contextlib import asynccontextmanager
from typing import Any
import asyncio
import subprocess
import re
import uuid
import shutil

from fastapi import Depends, FastAPI, HTTPException, Request, BackgroundTasks, UploadFile, File
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from . import database, schemas
from .analytics import calculate_utilization
from . import cycle_builder

# Setup lifecycle app untuk inisialisasi DB di startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    database.init_db()
    yield
    # Shutdown (tidak ada aksi khusus)

app = FastAPI(title="MineTrack AI API", version="0.1.0", lifespan=lifespan)

# CORS untuk dashboard React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Untuk dev, allow all. Produksi: ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# --- Rencana endpoint v2.0 (Minggu 2) ---

@app.post("/events", response_model=schemas.EventBatchResponse)
def ingest_events(
    batch: schemas.EventBatchRequest,
    db: sqlite3.Connection = Depends(database.get_db)
) -> schemas.EventBatchResponse:
    """Ingest batch event dari edge (idempoten)."""
    cursor = db.cursor()

    inserted = 0
    duplicates = 0

    for event in batch.events:
        payload_str = json.dumps(event.payload) if event.payload else None

        try:
            # INSERT OR IGNORE memastikan event duplikat (re-sync) tidak ditambahkan
            cursor.execute("""
                INSERT INTO events (ts, source, event_type, unit_id, zone_id, payload_json)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                event.ts,
                event.source,
                event.event_type,
                event.unit_id,
                event.zone_id,
                payload_str
            ))

            if cursor.rowcount > 0:
                inserted += 1

                # Agregasi instan untuk violation:
                if event.event_type == "ppe_violation" and event.payload:
                    violation_type = event.payload.get("violation_type")
                    person_id = event.payload.get("person_track_id", event.unit_id)
                    snapshot = event.payload.get("snapshot")
                    if violation_type and snapshot:
                        cursor.execute("""
                            INSERT INTO violations (ts, person_track_id, violation_type, snapshot_path, camera_id)
                            VALUES (?, ?, ?, ?, ?)
                        """, (event.ts, person_id, violation_type, snapshot, event.source))

            else:
                duplicates += 1

        except sqlite3.IntegrityError:
            # UNIQUE constraint trigger fallback (seharusnya di-handle oleh IGNORE,
            # tapi just in case DB layer constraint error)
            duplicates += 1

    db.commit()

    # Jika ada event fase di batch ini, rebuild tabel turunan phases & cycles
    has_phase_event = any(
        e.event_type in ("phase_started", "phase_ended") for e in batch.events
    )
    if has_phase_event:
        cycle_builder.rebuild_all(db)

    return schemas.EventBatchResponse(
        inserted=inserted,
        duplicates=duplicates,
        status="success"
    )

@app.get("/events", response_model=list[schemas.EventResponse])
def get_events(
    unit_id: str | None = None,
    event_type: str | None = None,
    db: sqlite3.Connection = Depends(database.get_db)
) -> list[dict[str, Any]]:
    """Mendapatkan riwayat event."""
    query = "SELECT * FROM events WHERE 1=1"
    params: list[Any] = []

    if unit_id:
        query += " AND unit_id = ?"
        params.append(unit_id)

    if event_type:
        query += " AND event_type = ?"
        params.append(event_type)

    query += " ORDER BY ts DESC LIMIT 1000"

    cursor = db.cursor()
    cursor.execute(query, params)
    rows = cursor.fetchall()

    return [dict(row) for row in rows]

@app.get("/units", response_model=list[schemas.UnitResponse])
def get_units(db: sqlite3.Connection = Depends(database.get_db)) -> list[dict[str, Any]]:
    """Mendapatkan daftar unit terdaftar."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM units")
    rows = cursor.fetchall()
    return [dict(row) for row in rows]

@app.get("/analytics/utilization", response_model=schemas.AnalyticsResult)
def get_utilization(
    unit_id: str,
    db: sqlite3.Connection = Depends(database.get_db)
) -> dict[str, Any]:
    """Mendapatkan data utilitas per unit."""
    cursor = db.cursor()
    cursor.execute("SELECT * FROM events WHERE unit_id = ? ORDER BY ts ASC", (unit_id,))
    rows = cursor.fetchall()

    if not rows:
        # Kembalikan state kosong jika tidak ada data
        return {
            "unit_id": unit_id,
            "utilization_pct": 0.0,
            "idle_time_sec": 0.0,
            "active_time_sec": 0.0,
            "zones_dwell": {},
            "status": "offline"
        }

    events = [dict(r) for r in rows]
    return calculate_utilization(events, unit_id)

@app.get("/violations", response_model=list[schemas.ViolationResponse])
def get_violations(
    date: str | None = None,
    violation_type: str | None = None,
    db: sqlite3.Connection = Depends(database.get_db)
) -> list[dict[str, Any]]:
    """Daftar pelanggaran APD."""
    query = "SELECT * FROM violations WHERE 1=1"
    params: list[Any] = []

    if date:
        query += " AND ts LIKE ?"
        params.append(f"{date}%")
    if violation_type:
        query += " AND violation_type = ?"
        params.append(violation_type)

    query += " ORDER BY ts DESC LIMIT 100"

    cursor = db.cursor()
    cursor.execute(query, params)
    return [dict(row) for row in cursor.fetchall()]

@app.get("/violations/summary")
def get_violations_summary(
    date: str | None = None,
    db: sqlite3.Connection = Depends(database.get_db)
) -> dict[str, Any]:
    """Agregat pelanggaran per tipe untuk chart."""
    query = "SELECT violation_type, COUNT(*) as count FROM violations WHERE 1=1"
    params: list[Any] = []

    if date:
        query += " AND ts LIKE ?"
        params.append(f"{date}%")

    query += " GROUP BY violation_type"

    cursor = db.cursor()
    cursor.execute(query, params)
    rows = cursor.fetchall()

    return {row["violation_type"]: row["count"] for row in rows}

@app.get("/snapshots/{filename}")
def get_snapshot(filename: str) -> FileResponse:
    """Melayani gambar bukti pelanggaran dari folder snapshots."""
    # Sesuai konfigurasi SNAPSHOT_DIR edge, idealnya folder ini berada di shared volume.
    # Secara default local mount ke data/output/snapshots
    import pathlib
    base_dir = pathlib.Path(__file__).parent.parent.parent.parent
    snapshot_dir = base_dir / "data" / "output" / "snapshots"
    file_path = snapshot_dir / filename

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Snapshot not found")

    return FileResponse(path=file_path)

@app.get("/cycles", response_model=list[schemas.CycleResponse])
def get_cycles(
    unit_id: str | None = None,
    db: sqlite3.Connection = Depends(database.get_db)
) -> list[dict[str, Any]]:
    """Daftar cycle per unit (F5)."""
    query = "SELECT * FROM cycles WHERE 1=1"
    params: list[Any] = []
    if unit_id:
        query += " AND unit_id = ?"
        params.append(unit_id)
    query += " ORDER BY ts_started DESC LIMIT 100"

    cursor = db.cursor()
    cursor.execute(query, params)
    return [dict(row) for row in cursor.fetchall()]

@app.get("/cycles/summary")
def get_cycles_summary(
    db: sqlite3.Connection = Depends(database.get_db)
) -> dict[str, Any]:
    """Rata-rata & anomali cycle per unit (F5).

    Anomali = cycle dengan total_s > 1.5 × rata-rata unit tersebut.
    """
    cursor = db.cursor()
    cursor.execute("SELECT unit_id, total_s FROM cycles ORDER BY unit_id")
    rows = cursor.fetchall()

    # Kelompokkan total_s per unit
    by_unit: dict[str, list[float]] = {}
    for r in rows:
        by_unit.setdefault(r["unit_id"], []).append(r["total_s"])

    summary = {}
    for unit_id, totals in by_unit.items():
        avg = sum(totals) / len(totals) if totals else 0.0
        anomaly_threshold = avg * 1.5
        anomalies = [t for t in totals if t > anomaly_threshold]
        summary[unit_id] = {
            "cycle_count": len(totals),
            "avg_cycle_s": round(avg, 1),
            "min_cycle_s": round(min(totals), 1) if totals else 0.0,
            "max_cycle_s": round(max(totals), 1) if totals else 0.0,
            "anomaly_count": len(anomalies),
        }

    return summary


# --- Live Feed (Simulated) — streaming video hasil inferensi (F1-F5 visual) ---
# CATATAN KEJUJURAN (CLAUDE.md §3): ini BUKAN RTSP live dari kamera, melainkan
# video yang SUDAH diproses pipeline edge (sudah ada bbox + label). RTSP live
# ada di CUT_LIST/roadmap. Endpoint ini hanya melayani file dari data/output.

# Whitelist feed yang boleh diakses (cegah path traversal + hanya aset demo).
_LIVE_FEEDS = {
    "phase": {"file": "phase_demo_ml.mp4", "label": "Phase Detection (ML)"},
    "phase_rule": {"file": "phase_demo_rule.mp4", "label": "Phase Detection (Rule)"},
    "ppe": {"file": "ppe_demo.mp4", "label": "PPE Compliance"},
    "tracking": {"file": "tracked_mining.mp4", "label": "Fleet Tracking"},
}


def _output_dir():
    import pathlib
    return pathlib.Path(__file__).parent.parent.parent.parent / "data" / "output"


@app.get("/live/feeds")
def list_live_feeds() -> list[dict[str, str]]:
    """Daftar feed simulasi yang tersedia (hanya yang file-nya ada)."""
    out = _output_dir()
    available = []
    for key, meta in _LIVE_FEEDS.items():
        if (out / meta["file"]).exists():
            available.append({"id": key, "label": meta["label"]})
    return available


@app.get("/live/stream/{feed_id}")
def stream_live_feed(feed_id: str, request: Request):
    """Stream video feed dengan dukungan HTTP Range (agar bisa play/seek di browser)."""
    meta = _LIVE_FEEDS.get(feed_id)
    if meta is None:
        raise HTTPException(status_code=404, detail="Feed tidak dikenal")

    file_path = _output_dir() / meta["file"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File feed tidak ditemukan")

    file_size = file_path.stat().st_size
    range_header = request.headers.get("range")

    # Tanpa Range: kirim seluruh file (fallback).
    if range_header is None:
        return FileResponse(path=file_path, media_type="video/mp4")

    # Parse "bytes=start-end"
    try:
        units, _, range_spec = range_header.partition("=")
        start_s, _, end_s = range_spec.partition("-")
        start = int(start_s) if start_s else 0
        end = int(end_s) if end_s else file_size - 1
    except ValueError:
        raise HTTPException(status_code=416, detail="Range tidak valid")

    end = min(end, file_size - 1)
    chunk_size = (end - start) + 1

    def _iter_file():
        with open(file_path, "rb") as f:
            f.seek(start)
            remaining = chunk_size
            block = 1024 * 1024  # 1MB per chunk
            while remaining > 0:
                data = f.read(min(block, remaining))
                if not data:
                    break
                remaining -= len(data)
                yield data

    headers = {
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Accept-Ranges": "bytes",
        "Content-Length": str(chunk_size),
    }
    return StreamingResponse(_iter_file(), status_code=206, headers=headers, media_type="video/mp4")

# --- Background Upload & Processing System (Task 22) ---
JOB_STATUS: dict[str, dict[str, Any]] = {}

def run_video_processing_task(job_id: str, video_path: str, run_fleet: bool, run_ppe: bool, run_phase: bool):
    """Fungsi pembungkus subprocess untuk menjalankan pipeline inferensi
    dan meng-extract progress dari log standard output."""
    JOB_STATUS[job_id]["status"] = "processing"

    import pathlib
    base_dir = pathlib.Path(__file__).parent.parent.parent.parent

    # Membangun perintah subprocess ke interpreter edge-inference.
    python_bin = str(base_dir / ".venv_edge" / "bin" / "python")
    edge_dir = str(base_dir / "services" / "edge-inference")
    model_yolo = str(base_dir / "models" / "yolo26_mining.onnx")
    zones = str(base_dir / "config" / "zones.json")

    cmd = [
        python_bin, "-m", "app.main",
        "--video", video_path,
        "--model", model_yolo,
        "--zones", zones
    ]

    if run_phase:
        model_excavator = str(base_dir / "models" / "excavator.onnx")
        model_phase = str(base_dir / "models" / "phase_classifier.onnx")
        cmd.extend([
            "--excavator-model", model_excavator,
            "--phase-model", model_phase
        ])

    if run_ppe:
        model_ppe = str(base_dir / "models" / "ppe_detector.onnx")
        cmd.extend([
            "--ppe-model", model_ppe
        ])

    # Force environment untuk mensimulasikan edge network
    env = os.environ.copy()
    if run_phase:
        env["USE_ML_PHASE_CLASSIFIER"] = "1"
    env["EDGE_ONLINE"] = "true"
    env["PYTHONUNBUFFERED"] = "1" # Agar stdout tidak ketahan di buffer

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=env,
            cwd=edge_dir,  # WAJIB agar `import app.*` bekerja
        )

        # Regex untuk mengekstrak string "Progress: Frame Asli 150/900"
        prog_pattern = re.compile(r"Progress: Frame Asli (\d+)/(\d+)")

        for line in iter(process.stdout.readline, ""):
            # print(f"[JOB {job_id}] {line.strip()}") # Opsional: debug
            match = prog_pattern.search(line)
            if match:
                cur = int(match.group(1))
                tot = int(match.group(2))
                # 0-50% progress adalah untuk Data Inference
                pct = int((cur / tot) * 50) if tot > 0 else 0
                JOB_STATUS[job_id]["progress_pct"] = pct
                JOB_STATUS[job_id]["current_frame"] = cur
                JOB_STATUS[job_id]["total_frames"] = tot

        process.wait()

        if process.returncode != 0:
            JOB_STATUS[job_id]["status"] = "failed"
            JOB_STATUS[job_id]["error"] = "Inference Pipeline gagal."
            return

        # --- AUTO-RENDER VIDEO PHASE (50% - 75% progress) ---
        if run_phase:
            JOB_STATUS[job_id]["status"] = "rendering_phase"
            script_phase = str(base_dir / "visualize_phase.py")
            cmd_phase = [python_bin, script_phase, "--use-ml", "--video", video_path]

            proc_phase = subprocess.Popen(
                cmd_phase, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=str(base_dir)
            )
            for line in iter(proc_phase.stdout.readline, ""):
                # Format: "  frame 100/750"
                m = re.search(r"frame (\d+)/(\d+)", line)
                if m:
                    cur = int(m.group(1))
                    tot = int(m.group(2))
                    pct = 50 + int((cur / tot) * 25) if tot > 0 else 50
                    JOB_STATUS[job_id]["progress_pct"] = pct
            proc_phase.wait()

            if proc_phase.returncode != 0:
                JOB_STATUS[job_id]["status"] = "failed"
                JOB_STATUS[job_id]["error"] = "Render Phase Video gagal."
                return
        else:
            JOB_STATUS[job_id]["progress_pct"] = 75

        # --- AUTO-RENDER VIDEO PPE (75% - 100% progress) ---
        if run_ppe:
            JOB_STATUS[job_id]["status"] = "rendering_ppe"
            script_ppe = str(base_dir / "visualize_ppe.py")
            cmd_ppe = [python_bin, script_ppe, "--video", video_path]

            proc_ppe = subprocess.Popen(
                cmd_ppe, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=str(base_dir)
            )
            for line in iter(proc_ppe.stdout.readline, ""):
                m = re.search(r"frame (\d+)/(\d+)", line)
                if m:
                    cur = int(m.group(1))
                    tot = int(m.group(2))
                    pct = 75 + int((cur / tot) * 25) if tot > 0 else 75
                    JOB_STATUS[job_id]["progress_pct"] = pct
            proc_ppe.wait()

            if proc_ppe.returncode != 0:
                JOB_STATUS[job_id]["status"] = "failed"
                JOB_STATUS[job_id]["error"] = "Render PPE Video gagal."
                return

        # Selesai
        JOB_STATUS[job_id]["status"] = "completed"
        JOB_STATUS[job_id]["progress_pct"] = 100

    except Exception as e:
        JOB_STATUS[job_id]["status"] = "failed"
        JOB_STATUS[job_id]["error"] = str(e)


@app.post("/jobs/upload")
async def upload_and_process_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    run_fleet: bool = True,
    run_ppe: bool = True,
    run_phase: bool = True
):
    """Menerima file video dan memasukkannya ke antrean pemrosesan di latar belakang.
    Bisa mengatur komponen mana yang ingin dieksekusi via Form Data.
    """
    job_id = str(uuid.uuid4())

    import pathlib
    base_dir = pathlib.Path(__file__).parent.parent.parent.parent
    upload_dir = base_dir / "data" / "videos"
    os.makedirs(upload_dir, exist_ok=True)

    safe_filename = f"{job_id}_{file.filename}"
    file_path = upload_dir / safe_filename

    JOB_STATUS[job_id] = {
        "status": "uploading",
        "progress_pct": 0,
        "current_frame": 0,
        "total_frames": 0,
        "filename": file.filename
    }

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        JOB_STATUS[job_id] = {"status": "failed", "error": f"Failed to save file: {str(e)}"}
        raise HTTPException(status_code=500, detail="Gagal mengunggah file.")

    JOB_STATUS[job_id]["status"] = "queued"

    # Lempar ke worker latar belakang dengan konfigurasi spesifik modul
    background_tasks.add_task(run_video_processing_task, job_id, str(file_path), run_fleet, run_ppe, run_phase)

    return {"job_id": job_id, "status": "queued", "message": "Video berhasil diunggah dan masuk antrean pemrosesan."}


@app.get("/jobs/status/{job_id}")
def get_job_status(job_id: str):
    """Mengecek status pemrosesan video."""
    if job_id not in JOB_STATUS:
        raise HTTPException(status_code=404, detail="Job ID tidak ditemukan.")
    return JOB_STATUS[job_id]
