"""Entry point edge-inference service (Minggu 1 & 2).

Pipeline: baca video -> deteksi (YOLO26 ONNX) -> tracking -> EVENT EMITTER.
Video dummy didapat dari data/videos/mining_sample.mp4.
"""

import argparse
import json
import os
import time
from collections.abc import Sequence

import cv2

from app.detector import YOLOONNXDetector
from app.event_emitter import EventEmitter
from app.excavator_detector import ExcavatorDetector
from app.phase_classifier import PhaseClassifier
from app.phase_classifier_ml import MLPhaseClassifier
from app.ppe_detector import PPEDetector
from app.tracker import TrackedObjectDict, Tracker

# Kelas track yang diperlakukan sebagai "ekskavator" untuk phase classification.
# Diisi oleh Excavator detector (dataset ACID). Model COCO sendiri tak punya kelas ini.
EXCAVATOR_CLASSES = {"excavator"}
TRUCK_CLASSES = {"haul_truck", "truck", "dump_truck"}


def load_zones(config_path: str) -> list[dict]:
    """Muat konfigurasi polygon zona kerja."""
    if not os.path.exists(config_path):
        print(f"Peringatan: File zona {config_path} tidak ditemukan, menggunakan tanpa zona.")
        return []
    with open(config_path) as f:
        data = json.load(f)
    return data.get("zones", [])


def run_ppe_on_persons(
    ppe_detector: PPEDetector,
    emitter: EventEmitter,
    frame,
    active_tracks: Sequence[TrackedObjectDict],
    timestamp_sec: float,
) -> int:
    """Crop tiap person → jalankan PPE detector → emit violation (Minggu 5).

    Return jumlah person yang dicek.
    """
    h, w = frame.shape[:2]
    checked = 0

    # Normalisasi class violation PPE ke format standard API
    VIOLATION_MAP = {
        "no_hardhat": "no_helmet",
        "no_safety_vest": "no_vest",
    }

    for trk in active_tracks:
        if trk["class_name"] != "person":
            continue

        x1, y1, x2, y2 = trk["bbox"]
        pad = 10
        cx1 = max(0, int(x1) - pad)
        cy1 = max(0, int(y1) - pad)
        cx2 = min(w, int(x2) + pad)
        cy2 = min(h, int(y2) + pad)
        if cx2 - cx1 < 2 or cy2 - cy1 < 2:
            continue

        person_crop = frame[cy1:cy2, cx1:cx2]
        ppe_dets = ppe_detector.detect(person_crop, conf_threshold=0.4)
        checked += 1

        person_track_id = f"person-{trk['track_id']}"

        for d in ppe_dets:
            if d.class_name in PPEDetector.VIOLATION_CLASSES:
                v_type = VIOLATION_MAP[d.class_name]
                # Emit violation (di dalam ada cek cooldown & save snapshot)
                emitter.emit_ppe_violation(
                    frame=frame,
                    person_track_id=person_track_id,
                    violation_type=v_type,
                    confidence=d.confidence,
                )

    return checked


def run_phase_classification(
    classifier,
    emitter: EventEmitter,
    active_tracks: Sequence[TrackedObjectDict],
    timestamp_sec: float,
    frame=None,
) -> None:
    """Klasifikasi fase tiap ekskavator → emit phase_started/phase_ended.

    Mendukung rule-based (PhaseClassifier) maupun ML (MLPhaseClassifier).
    """
    truck_bboxes = [t["bbox"] for t in active_tracks if t["class_name"] in TRUCK_CLASSES]

    for trk in active_tracks:
        if trk["class_name"] not in EXCAVATOR_CLASSES:
            continue
        unit_id = f"EXC-{trk['track_id']}"

        # Cek apakah ini model ML (return tuple: phase, conf) atau rule-based (return str).
        # Classifier ML butuh `frame` untuk ekstraksi crop.
        if hasattr(classifier, "load"):
            phase, conf = classifier.classify(
                trk["track_id"], trk["bbox"], timestamp_sec, frame, truck_bboxes
            )
        else:
            phase = classifier.classify(trk["track_id"], trk["bbox"], timestamp_sec, truck_bboxes)
            conf = 1.0

        emitter.emit_phase_change(unit_id, phase, confidence=conf)


def process_video(
    video_path: str,
    model_path: str,
    zones_config: str,
    ppe_model_path: str | None = None,
    phase_rules_path: str | None = None,
    excavator_model_path: str | None = None,
    phase_model_path: str | None = None,
    progress_callback=None,
) -> None:
    """Proses video dari awal sampai akhir, emit event (simulasi offline-first).

    Jika ppe_model_path diberikan, jalankan PPE detector (model TERPISAH) pada
    crop tiap person → emit ppe_violation (Minggu 5).
    Jika excavator_model_path diberikan, jalankan Excavator detector (model TERPISAH)
    pada full frame → track alat berat → PhaseClassifier → phase events (Minggu 8/9).
    Jika phase_rules_path diberikan, jalankan PhaseClassifier pada track ekskavator.
    """
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video tidak ditemukan: {video_path}")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model tidak ditemukan: {model_path}")

    print("--- Memulai pipeline inference ---")
    print(f"Video: {video_path}")
    print(f"Model: {model_path}")

    zones = load_zones(zones_config)

    # 1. Inisialisasi Model, Tracker, & Event Emitter
    detector = YOLOONNXDetector()
    detector.load(model_path)
    # max_missed=30 (~1s): alat berat terdeteksi ~60-67% frame, perlu toleransi gap
    # lebih besar agar 1 unit tetap 1 track (tidak pecah jadi ID baru terus).
    tracker = Tracker(min_hits=3, max_missed=30)
    emitter = EventEmitter()

    # 1b. PPE detector — MODEL TERPISAH (opsional; skip kalau path tidak ada)
    ppe_detector: PPEDetector | None = None
    if ppe_model_path and os.path.exists(ppe_model_path):
        ppe_detector = PPEDetector()
        ppe_detector.load(ppe_model_path)
        print("PPE detection: AKTIF")
    else:
        print("PPE detection: NONAKTIF (model tidak diberikan)")

    # 1c. Excavator detector — MODEL TERPISAH (opsional; dataset ACID/CC0)
    excavator_detector: ExcavatorDetector | None = None
    if excavator_model_path and os.path.exists(excavator_model_path):
        excavator_detector = ExcavatorDetector()
        excavator_detector.load(excavator_model_path)
        print("Excavator detection: AKTIF")
    else:
        print("Excavator detection: NONAKTIF (model tidak diberikan)")

    # 1d. Phase classifier — ML atau RULE-BASED
    phase_classifier = None
    if phase_model_path and os.path.exists(phase_model_path):
        phase_classifier = MLPhaseClassifier()
        phase_classifier.load(phase_model_path)
        print("Phase classification: AKTIF (ML/MobileNet)")
    elif phase_rules_path and os.path.exists(phase_rules_path):
        phase_classifier = PhaseClassifier(phase_rules_path)
        print("Phase classification: AKTIF (Rule-based Fallback)")
    else:
        print("Phase classification: NONAKTIF")

    # 2. Inisialisasi Video Capture
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps <= 0:
        fps = 25.0

    # Optimasi Engineer: Skip frame jika video FPS terlalu tinggi (>30)
    # Alat berat bergerak lambat, kita hanya perlu memproses ~10-15 frame per detik
    frame_skip = 1
    if fps > 30:
        frame_skip = int(fps // 15)  # Misal 60 FPS -> proses 1 dari tiap 4 frame
        print(
            f"Video high framerate ({fps} FPS). Frame_skip diatur ke: {frame_skip} untuk optimasi."
        )

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_idx = 0
    processed_frames = 0
    start_time = time.time()

    # Pastikan buffer edge dibersihkan/dikirim setiap 2 detik waktu video
    sync_interval_frames = int(fps * 2)
    # PPE inference lebih berat → jalankan tiap 1 detik saja
    ppe_interval_frames = int(fps)
    ppe_check_count = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1
        timestamp_sec = frame_idx / fps

        # Lewati frame jika terkena aturan skip
        if frame_idx % frame_skip != 0:
            continue

        processed_frames += 1

        # A. Deteksi objek (YOLO26 ONNX — person, truck COCO)
        detections = detector.detect(frame, conf_threshold=0.3)

        # A2. Deteksi alat berat (model terpisah ACID — excavator, dump_truck, dozer, dll)
        # conf 0.3: alat berat bergerak lambat & besar; deteksi rapat penting agar track
        # tidak putus (fase butuh track kontinu). Lihat BUILD_LOG Fase 3 soal kalibrasi ini.
        if excavator_detector is not None:
            detections = detections + excavator_detector.detect(frame, conf_threshold=0.3)

        # B. Multi-Object Tracking (gabungan semua deteksi)
        active_tracks = tracker.update(detections, frame_idx, timestamp_sec)

        # C. Analisis event: apakah masuk zona? objek baru muncul?
        emitter.process_frame_tracks(active_tracks, zones)

        # C2. PPE check pada crop tiap person (model terpisah). Emit violation + snapshot.
        if ppe_detector is not None and frame_idx % ppe_interval_frames == 0:
            ppe_check_count += run_ppe_on_persons(
                ppe_detector, emitter, frame, active_tracks, timestamp_sec
            )

        # C3. Phase classification tiap ekskavator. Emit phase_started/ended.
        if phase_classifier is not None:
            run_phase_classification(phase_classifier, emitter, active_tracks, timestamp_sec, frame)

        # D. Flush sinkronisasi ke backend jika saatnya tiba (sync berbasis time/fps)
        if frame_idx % sync_interval_frames < frame_skip:
            emitter.flush()

        if processed_frames % 50 == 0:
            elapsed = time.time() - start_time
            current_fps = processed_frames / elapsed
            print(
                f"Progress: Frame Asli {frame_idx}/{total_frames} | Waktu Video "
                f"{timestamp_sec:.1f}s | Speed: {current_fps:.1f} FPS-proses - Aktif: "
                f"{len(active_tracks)}"
            )

        if progress_callback and frame_idx % (frame_skip * 5) == 0:
            progress_callback(frame_idx, total_frames, time.time() - start_time)

    # Sisa buffer dikirim di akhir
    emitter.flush()

    if progress_callback:
        progress_callback(total_frames, total_frames, time.time() - start_time)

    cap.release()
    total_time = time.time() - start_time
    print("--- Selesai ---")
    print(f"Total waktu pemrosesan: {total_time:.2f} detik")
    print(f"Rata-rata kecepatan murni (processed frame): {processed_frames / total_time:.1f} FPS")


def main() -> None:
    parser = argparse.ArgumentParser(description="Edge Inference Pipeline")
    parser.add_argument(
        "--video", type=str, default="/app/videos/mining_sample.mp4", help="Path to input video"
    )
    parser.add_argument(
        "--model", type=str, default="/app/models/yolo26_mining.onnx", help="Path to ONNX model"
    )
    parser.add_argument(
        "--zones", type=str, default="/app/config/zones.json", help="Path config zone"
    )
    parser.add_argument(
        "--ppe-model", type=str, default=None, help="Path to PPE ONNX model (opsional)"
    )
    parser.add_argument(
        "--phase-rules", type=str, default=None, help="Path to phase_rules.yaml (opsional)"
    )
    parser.add_argument(
        "--excavator-model", type=str, default=None, help="Path to Excavator ONNX model (opsional)"
    )
    parser.add_argument(
        "--phase-model",
        type=str,
        default=None,
        help="Path to ML Phase Classifier ONNX model (opsional)",
    )

    args = parser.parse_args()

    # Resolusi environment variables jika argument default
    model_path = os.environ.get("MODEL_PATH", args.model)
    if model_path is None:
        model_path = args.model

    ppe_model_path = os.environ.get("PPE_MODEL_PATH", args.ppe_model)
    phase_rules_path = os.environ.get("PHASE_RULES_PATH", args.phase_rules)
    excavator_model_path = os.environ.get("EXCAVATOR_MODEL_PATH", args.excavator_model)
    phase_model_path = os.environ.get("PHASE_MODEL_PATH", args.phase_model)

    # Prioritaskan ML jika flag USE_ML_PHASE_CLASSIFIER ada
    if os.environ.get("USE_ML_PHASE_CLASSIFIER", "false").lower() in ("true", "1", "yes"):
        if not phase_model_path:
            # Fallback path dummy jika ML dipaksa tapi path tidak diset
            phase_model_path = "/app/models/dummy_phase_classifier.onnx"
    else:
        # Paksa fallback ke rule-based dengan mengabaikan ML model jika ML tak diaktifkan
        phase_model_path = None

    process_video(
        args.video,
        model_path,
        args.zones,
        ppe_model_path,
        phase_rules_path,
        excavator_model_path,
        phase_model_path,
    )


if __name__ == "__main__":
    main()
