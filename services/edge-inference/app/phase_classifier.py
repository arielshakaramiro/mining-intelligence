"""Phase Classifier (rule-based) — MineTrack AI Fase 3 (F5).

Mengklasifikasikan fase aktivitas ekskavator (digging / swing / dumping / idle)
dari dinamika bounding box hasil tracking. Rule-based dulu sesuai keputusan
Arsitektur.md §3 & PRD F5 — upgrade ke classifier ringan hanya jika heuristik
mentok (keputusan wajib dicatat di BUILD_LOG).

Sinyal yang dipakai (Arsitektur.md §3):
  - IoU/overlap bbox ekskavator ↔ bbox truk  -> dumping
  - Perubahan centroid & aspect ratio antar frame -> swing
  - Stabilitas posisi + durasi -> digging vs idle

CATATAN KEJUJURAN: input classifier ini adalah track ekskavator. Model deteksi
ekskavator asli (hasil fine-tune) adalah pekerjaan pasca-v1.0; mesin klasifikasi
ini sudah siap & teruji sehingga tinggal dicolok begitu model tersebut ada.
"""

from collections import deque
from dataclasses import dataclass, field
from typing import Any

import yaml

# Tipe bbox: (x1, y1, x2, y2)
BBox = tuple[float, float, float, float]


def _centroid(bbox: BBox) -> tuple[float, float]:
    return ((bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0)


def _aspect_ratio(bbox: BBox) -> float:
    w = max(1e-6, bbox[2] - bbox[0])
    h = max(1e-6, bbox[3] - bbox[1])
    return w / h


def iou(a: BBox, b: BBox) -> float:
    """Intersection-over-Union dua bbox."""
    ix1 = max(a[0], b[0])
    iy1 = max(a[1], b[1])
    ix2 = min(a[2], b[2])
    iy2 = min(a[3], b[3])
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


@dataclass
class _TrackState:
    """State per track ekskavator untuk smoothing & durasi fase."""

    prev_centroid: tuple[float, float] | None = None
    prev_aspect: float | None = None
    centroid_deltas: deque = field(default_factory=lambda: deque(maxlen=5))
    current_phase: str = "idle"
    phase_since_ts: float = 0.0


class PhaseClassifier:
    """Klasifikasi fase ekskavator berbasis aturan (config-driven)."""

    def __init__(self, rules_path: str) -> None:
        with open(rules_path) as f:
            self.rules: dict[str, Any] = yaml.safe_load(f)

        window = int(self.rules.get("general", {}).get("smoothing_window", 5))
        self._window = window
        self._states: dict[int, _TrackState] = {}

    def _avg_delta(self, state: _TrackState) -> float:
        if not state.centroid_deltas:
            return 0.0
        return sum(state.centroid_deltas) / len(state.centroid_deltas)

    def classify(
        self,
        track_id: int,
        exc_bbox: BBox,
        timestamp_sec: float,
        truck_bboxes: list[BBox] | None = None,
    ) -> str:
        """Kembalikan fase ekskavator saat ini: digging|swing|dumping|idle.

        Args:
            track_id: id track ekskavator (untuk memelihara state per unit)
            exc_bbox: bbox ekskavator pada frame ini
            timestamp_sec: timestamp frame (dari log, bukan posisi stream)
            truck_bboxes: daftar bbox truk pada frame ini (untuk cek dumping)
        """
        state = self._states.get(track_id)
        if state is None:
            state = _TrackState(
                centroid_deltas=deque(maxlen=self._window),
                phase_since_ts=timestamp_sec,
            )
            self._states[track_id] = state

        centroid = _centroid(exc_bbox)
        aspect = _aspect_ratio(exc_bbox)

        # Hitung gerakan antar-frame
        delta = 0.0
        aspect_delta = 0.0
        if state.prev_centroid is not None:
            dx = centroid[0] - state.prev_centroid[0]
            dy = centroid[1] - state.prev_centroid[1]
            delta = (dx * dx + dy * dy) ** 0.5
        if state.prev_aspect is not None:
            aspect_delta = abs(aspect - state.prev_aspect)

        state.centroid_deltas.append(delta)
        avg_delta = self._avg_delta(state)

        state.prev_centroid = centroid
        state.prev_aspect = aspect

        phase = self._decide_phase(exc_bbox, avg_delta, aspect_delta, truck_bboxes or [])

        # Update durasi fase
        if phase != state.current_phase:
            state.current_phase = phase
            state.phase_since_ts = timestamp_sec

        return phase

    def _decide_phase(
        self,
        exc_bbox: BBox,
        avg_delta: float,
        aspect_delta: float,
        truck_bboxes: list[BBox],
    ) -> str:
        r = self.rules

        # 1. DUMPING — overlap dengan truk (prioritas tertinggi)
        min_iou = r["dumping"]["min_iou_with_truck"]
        for tb in truck_bboxes:
            if iou(exc_bbox, tb) >= min_iou:
                return "dumping"

        # 2. SWING — gerakan cepat + perubahan aspect ratio (arm berputar)
        if (
            avg_delta >= r["swing"]["min_centroid_delta_px"]
            or aspect_delta >= r["swing"]["min_aspect_ratio_delta"]
        ):
            return "swing"

        # 3. DIGGING — gerakan kecil terkendali (arm naik-turun di tempat)
        if (
            avg_delta >= r["digging"]["min_centroid_delta_px"]
            and avg_delta < r["digging"]["max_centroid_delta_px"]
        ):
            return "digging"

        # 4. IDLE — nyaris diam
        return "idle"

    def reset(self, track_id: int | None = None) -> None:
        """Bersihkan state (satu track atau semua)."""
        if track_id is None:
            self._states.clear()
        else:
            self._states.pop(track_id, None)
