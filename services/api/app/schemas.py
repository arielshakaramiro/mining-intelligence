"""Pydantic schemas — sumber kebenaran: docs/dokumentasi_teknis.md §2 dan §4."""

from typing import Any

from pydantic import BaseModel, Field


# --- Schemas untuk Tracking & Analytics (v1.x carry-over) ---
class TrackedObject(BaseModel):
    track_id: int
    class_name: str
    frame_idx: int
    timestamp_sec: float
    bbox: tuple[float, float, float, float]
    centroid: tuple[float, float]


class AnalyticsResult(BaseModel):
    unit_id: str
    utilization_pct: float
    idle_time_sec: float
    active_time_sec: float
    zones_dwell: dict[str, float]
    status: str


# --- Schemas untuk Event Ingest (v2.0) ---
class BaseEventPayload(BaseModel):
    """Payload fleksibel untuk event."""

    pass


class EventCreate(BaseModel):
    """Skema validasi 1 event saat masuk ke API (Edge -> API)."""

    ts: str = Field(..., description="ISO 8601 UTC")
    source: str = Field(..., description="ID dari edge device, mis. 'edge-01'")
    event_type: str = Field(
        ...,
        description="track_started|zone_entered|zone_exited|track_lost|ppe_violation|phase_started|phase_ended",
    )
    unit_id: str | None = None
    zone_id: str | None = None
    payload: dict[str, Any] | None = None


class EventBatchRequest(BaseModel):
    """Batch dari edge, di-buffer dan dikirim secara batch."""

    events: list[EventCreate]


class EventResponse(BaseModel):
    """Response baca dari GET /events"""

    id: int
    ts: str
    source: str
    event_type: str
    unit_id: str | None
    zone_id: str | None
    payload_json: str | None


class EventBatchResponse(BaseModel):
    """Balasan saat POST /events"""

    inserted: int
    duplicates: int
    status: str


class UnitResponse(BaseModel):
    """Balasan dari GET /units"""

    unit_id: str
    unit_type: str
    label: str | None


class ViolationResponse(BaseModel):
    """Skema response GET /violations"""

    id: int
    ts: str
    person_track_id: str
    violation_type: str
    snapshot_path: str
    camera_id: str


class CycleResponse(BaseModel):
    """Skema response GET /cycles"""

    id: int
    unit_id: str
    ts_started: str
    ts_ended: str
    digging_s: float | None
    swing_s: float | None
    dumping_s: float | None
    total_s: float
