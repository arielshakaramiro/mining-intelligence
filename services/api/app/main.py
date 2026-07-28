"""FastAPI backend MineTrack AI.

Endpoint lengkap: docs/dokumentasi_teknis.md §1-2.
"""
import json
import sqlite3
import os
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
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
