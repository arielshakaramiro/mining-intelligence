"""Multi-object tracking.

Implementasi centroid/IoU tracking sederhana untuk MVP MineTrack AI.
Menghindari dependensi C++ eksternal (lap, cython_bbox) agar container edge-inference
mudah di-build dan di-maintain (sesuai docs/maintenance.md).

Output berupa TrackedObject sesuai docs/dokumentasi_teknis.md §4.
"""

from dataclasses import dataclass
from typing import TypedDict

import numpy as np
from scipy.optimize import linear_sum_assignment

from .base_detector import Detection


class TrackedObjectDict(TypedDict):
    """Format dict yang bisa diserialisasi langsung."""

    track_id: int
    class_name: str
    frame_idx: int
    timestamp_sec: float
    bbox: tuple[float, float, float, float]
    centroid: tuple[float, float]


@dataclass
class Track:
    """State internal untuk satu objek yang dilacak."""

    track_id: int
    class_name: str
    bbox: tuple[float, float, float, float]
    centroid: tuple[float, float]
    missed_frames: int = 0
    hit_streak: int = 0


class Tracker:
    """SORT-like tracker berbasis Centroid Distance.

    Karena kendaraan tambang besar tidak terlalu gesit, centroid distance
    sudah sangat cukup untuk MVP sebelum butuh algoritma kompleks seperti BoT-SORT.
    """

    def __init__(
        self, max_missed: int = 30, min_hits: int = 3, distance_threshold: float = 100.0
    ) -> None:
        self.max_missed = max_missed
        self.min_hits = min_hits
        self.distance_threshold = distance_threshold
        self.tracks: list[Track] = []
        self.next_id = 1

    def update(
        self, detections: list[Detection], frame_idx: int, timestamp_sec: float
    ) -> list[TrackedObjectDict]:
        """Update tracker state dengan list Detection baru dan return objek yang sedang aktif."""

        # 1. Konversi deteksi baru ke centroids
        det_centroids = []
        for d in detections:
            cx = (d.bbox[0] + d.bbox[2]) / 2.0
            cy = (d.bbox[1] + d.bbox[3]) / 2.0
            det_centroids.append((cx, cy))

        # 2. Jika belum ada track aktif, daftarkan semua
        if not self.tracks:
            for d, c in zip(detections, det_centroids, strict=False):
                self.tracks.append(Track(self.next_id, d.class_name, d.bbox, c, hit_streak=1))
                self.next_id += 1
            return self._get_active_tracks(frame_idx, timestamp_sec)

        # 3. Jika tidak ada deteksi tapi ada track aktif, tambah missed count
        if not detections:
            for t in self.tracks:
                t.missed_frames += 1
            self.tracks = [t for t in self.tracks if t.missed_frames <= self.max_missed]
            return self._get_active_tracks(frame_idx, timestamp_sec)

        # 4. Asosiasi Track vs Detection (Hungarian Algorithm pada Centroid Distance)
        track_centroids = [t.centroid for t in self.tracks]

        cost_matrix = np.zeros((len(self.tracks), len(detections)), dtype=np.float32)
        for i, tc in enumerate(track_centroids):
            for j, dc in enumerate(det_centroids):
                dist = np.sqrt((tc[0] - dc[0]) ** 2 + (tc[1] - dc[1]) ** 2)
                cost_matrix[i, j] = dist

        # Hungarian assignment
        row_ind, col_ind = linear_sum_assignment(cost_matrix)

        unmatched_tracks = set(range(len(self.tracks)))
        unmatched_dets = set(range(len(detections)))

        # Update track yang match
        for r, c in zip(row_ind, col_ind, strict=False):
            if cost_matrix[r, c] > self.distance_threshold:
                # Terlalu jauh, jangan di-match
                continue

            track = self.tracks[r]
            det = detections[c]

            track.bbox = det.bbox
            track.centroid = det_centroids[c]
            track.missed_frames = 0
            track.hit_streak += 1

            unmatched_tracks.discard(r)
            unmatched_dets.discard(c)

        # Tandai yang tidak match
        for r in unmatched_tracks:
            self.tracks[r].missed_frames += 1

        # Buat track baru untuk deteksi yang tidak match
        for c in unmatched_dets:
            det = detections[c]
            self.tracks.append(
                Track(
                    track_id=self.next_id,
                    class_name=det.class_name,
                    bbox=det.bbox,
                    centroid=det_centroids[c],
                    hit_streak=1,
                )
            )
            self.next_id += 1

        # Hapus track yang kelamaan hilang
        self.tracks = [t for t in self.tracks if t.missed_frames <= self.max_missed]

        return self._get_active_tracks(frame_idx, timestamp_sec)

    def _get_active_tracks(self, frame_idx: int, timestamp_sec: float) -> list[TrackedObjectDict]:
        """Kembalikan track yang cukup stabil untuk ditampilkan."""
        active = []
        for t in self.tracks:
            # Hanya tampilkan objek yang sudah dikonfirmasi beberapa frame (mencegah ghosting)
            if t.hit_streak >= self.min_hits or self.min_hits == 1:
                active.append(
                    {
                        "track_id": t.track_id,
                        "class_name": t.class_name,
                        "frame_idx": frame_idx,
                        "timestamp_sec": timestamp_sec,
                        "bbox": t.bbox,
                        "centroid": t.centroid,
                    }
                )
        return active
