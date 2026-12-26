"""Event Emitter & Buffer (Simulasi Edge to Cloud offline-first).

Buffer menampung event. Jika online, lakukan flush POST /events.
Jika offline, data tertahan di buffer lokal Edge.

Minggu 5: Ditambahkan emit_ppe_violation() dengan cooldown dan snapshot.
"""

import datetime
import os
from typing import Any

import cv2
import numpy as np
import requests

from .tracker import TrackedObjectDict

API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")
EDGE_SOURCE_ID = os.environ.get("EDGE_SOURCE_ID", "edge-01")

# Cooldown: 1 violation per person per COOLDOWN_S detik (docs/dokumentasi_teknis.md §4)
COOLDOWN_S = int(os.environ.get("COOLDOWN_S", "30"))

# Path untuk menyimpan snapshot bukti pelanggaran
SNAPSHOT_DIR = os.environ.get("SNAPSHOT_DIR", "data/output/snapshots")


class EventEmitter:
    def __init__(self) -> None:
        self.buffer: list[dict[str, Any]] = []
        # State lama dari zona & track untuk deteksi transisi event
        self.active_tracks: set[int] = set()
        self.track_zones: dict[int, str] = {}  # track_id -> zone_id

        # Simulasi network flag
        self.is_online: bool = os.environ.get("EDGE_ONLINE", "true").lower() == "true"

        # Cooldown state: (person_track_id, violation_type) -> last violation timestamp
        self._violation_cooldown: dict[tuple[str, str], datetime.datetime] = {}

        # State fase per unit ekskavator: unit_id -> fase yang sedang berjalan
        self._current_phase: dict[str, str] = {}

        # Pastikan folder snapshot ada
        os.makedirs(SNAPSHOT_DIR, exist_ok=True)

    def _create_event(
        self, event_type: str, unit_id: str, zone_id: str | None = None, payload: dict | None = None
    ) -> None:
        """Buat satu event standar dan masukkan ke buffer."""
        now_iso = datetime.datetime.now(datetime.UTC).isoformat()

        event = {
            "ts": now_iso,
            "source": EDGE_SOURCE_ID,
            "event_type": event_type,
            "unit_id": unit_id,
            "zone_id": zone_id,
            "payload": payload or {},
        }
        self.buffer.append(event)
        print(f"[EVENT] {event_type} - Unit: {unit_id} - Zone: {zone_id}")

    def _is_on_cooldown(self, person_track_id: str, violation_type: str) -> bool:
        """Cek apakah violation untuk orang+tipe ini masih dalam cooldown."""
        key = (person_track_id, violation_type)
        last = self._violation_cooldown.get(key)
        if last is None:
            return False
        now = datetime.datetime.now(datetime.UTC)
        elapsed = (now - last).total_seconds()
        return elapsed < COOLDOWN_S

    def _save_snapshot(self, frame: np.ndarray, person_track_id: str, violation_type: str) -> str:
        """Simpan snapshot frame sebagai bukti pelanggaran. Return path relatif."""
        ts_str = datetime.datetime.now(datetime.UTC).strftime("%Y%m%dT%H%M%S")
        filename = f"{ts_str}_{person_track_id}_{violation_type}.jpg"
        filepath = os.path.join(SNAPSHOT_DIR, filename)
        cv2.imwrite(filepath, frame)
        return filename

    def emit_ppe_violation(
        self,
        frame: np.ndarray,
        person_track_id: str,
        violation_type: str,
        confidence: float,
    ) -> bool:
        """Emit event ppe_violation jika tidak dalam cooldown.

        Args:
            frame: Frame penuh untuk snapshot (bukan crop)
            person_track_id: ID track orang yang melanggar (misalnya "person-3")
            violation_type: "no_helmet" atau "no_vest"
            confidence: confidence score dari PPE detector

        Returns:
            True jika violation diterbitkan, False jika terkena cooldown.
        """
        # Cek cooldown
        if self._is_on_cooldown(person_track_id, violation_type):
            return False

        # Simpan snapshot bukti
        snapshot_filename = self._save_snapshot(frame, person_track_id, violation_type)

        # Emit event
        self._create_event(
            "ppe_violation",
            person_track_id,
            payload={
                "violation_type": violation_type,
                "person_track_id": person_track_id,
                "snapshot": snapshot_filename,
                "confidence": round(confidence, 3),
            },
        )

        # Update cooldown state
        key = (person_track_id, violation_type)
        self._violation_cooldown[key] = datetime.datetime.now(datetime.UTC)

        print(
            f"  🚨 [VIOLATION] {violation_type} - {person_track_id} (conf: {confidence:.2f}) "
            f"-> snapshot: {snapshot_filename}"
        )
        return True

    def emit_phase_change(self, unit_id: str, new_phase: str, confidence: float = 1.0) -> bool:
        """Emit phase_ended (fase lama) + phase_started (fase baru) saat fase unit berubah.

        Durasi cycle nanti dihitung di backend DARI TIMESTAMP event ini (bukan stream),
        sesuai Arsitektur.md §4. Return True jika ada transisi yang di-emit.
        """
        prev_phase = self._current_phase.get(unit_id)
        if prev_phase == new_phase:
            return False  # tidak ada transisi

        # Tutup fase sebelumnya
        if prev_phase is not None:
            self._create_event("phase_ended", unit_id, payload={"phase": prev_phase})

        # Buka fase baru
        self._create_event(
            "phase_started",
            unit_id,
            payload={"phase": new_phase, "confidence": round(confidence, 3)},
        )
        self._current_phase[unit_id] = new_phase
        return True

    def process_frame_tracks(
        self, tracks: list[TrackedObjectDict], zones: list[dict[str, Any]]
    ) -> None:
        """Analisis frame saat ini dan perhatikan jika ada event (start/lost/zone)."""
        current_track_ids = set([t["track_id"] for t in tracks])

        # 1. Deteksi New Tracks (track_started)
        new_tracks = current_track_ids - self.active_tracks
        for track in tracks:
            tid = track["track_id"]
            if tid in new_tracks:
                uid = f"{track['class_name']}-{tid}"
                self._create_event(
                    "track_started", uid, payload={"class_name": track["class_name"]}
                )
                self.active_tracks.add(tid)

        # 2. Deteksi Lost Tracks (track_lost)
        lost_tracks = self.active_tracks - current_track_ids
        for tid in lost_tracks:
            uid = f"track-{tid}"
            self._create_event("track_lost", uid)
            self.active_tracks.remove(tid)
            if tid in self.track_zones:
                del self.track_zones[tid]

        # 3. Deteksi Pergerakan Zona (zone_entered, zone_exited)
        for track in tracks:
            tid = track["track_id"]
            uid = f"{track['class_name']}-{tid}"
            cx, cy = track["centroid"]

            current_zone = None
            for z in zones:
                poly = np.array(z["polygon"], np.int32)
                if cv2.pointPolygonTest(poly, (cx, cy), False) >= 0:
                    current_zone = z["id"]
                    break

            prev_zone = self.track_zones.get(tid)

            if current_zone != prev_zone:
                if prev_zone is not None:
                    self._create_event("zone_exited", uid, zone_id=prev_zone)

                if current_zone is not None:
                    self._create_event("zone_entered", uid, zone_id=current_zone)

                if current_zone is not None:
                    self.track_zones[tid] = current_zone
                elif tid in self.track_zones:
                    del self.track_zones[tid]

    def flush(self) -> None:
        """Kirim buffer ke API jika sedang online."""
        if not self.is_online:
            return

        if not self.buffer:
            return

        payload = {"events": self.buffer}
        try:
            resp = requests.post(f"{API_BASE_URL}/events", json=payload, timeout=5)
            if resp.status_code in [200, 201]:
                print(f"[SYNC] Berhasil mengirim {len(self.buffer)} events ke Cloud.")
                self.buffer.clear()
            else:
                print(f"[SYNC ERR] API menolak: {resp.status_code}")
        except requests.exceptions.RequestException:
            print("[SYNC ERR] Koneksi API gagal, data tertahan di buffer Edge.")
