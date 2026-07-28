"""Alat ekstraksi dataset untuk Phase Classifier v2 (F5).

Menjalankan pipeline (Detector -> ExcavatorDetector -> Tracker -> PhaseClassifier
rule-based) pada video, lalu untuk tiap ekskavator memotong (crop) area bounding box-nya
dan menyimpannya sebagai JPG ke dalam struktur folder class (ImageFolder):
  data/phase_dataset/
    ├─ digging/
    ├─ dumping/
    ├─ idle/
    └─ swing/

CATATAN JUJUR UNTUK PORTOFOLIO: dataset ini adalah "weakly labeled" karena
berasal dari output heuristik rule-based saat ini. Ini adalah langkah bootstrap;
dataset ini tetap harus diinspeksi dan dibersihkan secara manual sebelum
digunakan melatih CNN (MobileNet).

Menjalankan:
  python tools/extract_phase_dataset.py --video data/videos/excavator_loading_dump_truck_4.mp4
"""
import argparse
import os
import pathlib
import sys
import time

import cv2

# Pastikan package `app` edge-inference bisa diimpor saat dijalankan dari root repo.
_EDGE_DIR = pathlib.Path(__file__).parent.parent / "services" / "edge-inference"
sys.path.insert(0, str(_EDGE_DIR))

from app.detector import YOLOONNXDetector  # noqa: E402
from app.excavator_detector import ExcavatorDetector  # noqa: E402
from app.phase_classifier import PhaseClassifier  # noqa: E402
from app.tracker import Tracker  # noqa: E402

DEFAULT_VIDEO = "data/videos/excavator_loading_dump_truck_4.mp4"
DEFAULT_VEHICLE_MODEL = "models/yolo26_mining.onnx"
DEFAULT_EXCAVATOR_MODEL = "models/excavator.onnx"
DEFAULT_RULES = "config/phase_rules.yaml"
OUTPUT_DIR = "data/phase_dataset"

# Batasan: jangan ambil semua frame (terlalu banyak dan highly correlated).
# Ambil setiap N frame. Alat berat bergerak lambat.
FRAME_SKIP = 5


def setup_folders() -> None:
    for phase in ["digging", "dumping", "idle", "swing"]:
        os.makedirs(os.path.join(OUTPUT_DIR, phase), exist_ok=True)


def crop_with_padding(frame, bbox, pad: int = 10):
    """Crop bbox dengan padding minimal (pola mirip PPE detector)."""
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = bbox
    cx1 = max(0, int(x1) - pad)
    cy1 = max(0, int(y1) - pad)
    cx2 = min(w, int(x2) + pad)
    cy2 = min(h, int(y2) + pad)

    if cx2 - cx1 < 2 or cy2 - cy1 < 2:
        return None
    return frame[cy1:cy2, cx1:cx2]


def main() -> None:
    parser = argparse.ArgumentParser(description="Ekstraksi Dataset Phase Classifier")
    parser.add_argument("--video", default=DEFAULT_VIDEO)
    parser.add_argument("--skip", type=int, default=FRAME_SKIP, help="Ambil tiap N frame")
    args = parser.parse_args()

    setup_folders()

    # Load model & pipeline
    detector = YOLOONNXDetector()
    detector.load(DEFAULT_VEHICLE_MODEL)

    exc_detector = ExcavatorDetector()
    exc_detector.load(DEFAULT_EXCAVATOR_MODEL)

    tracker = Tracker(min_hits=3, max_missed=30)
    phase_classifier = PhaseClassifier(DEFAULT_RULES)

    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    video_name = os.path.splitext(os.path.basename(args.video))[0]

    frame_idx = 0
    saved_count = {"digging": 0, "dumping": 0, "idle": 0, "swing": 0}
    start_time = time.time()

    print(f"Memulai ekstraksi dataset dari {args.video}...")
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1

        # 1. Pipeline deteksi
        dets = detector.detect(frame, conf_threshold=0.3)
        dets += exc_detector.detect(frame, conf_threshold=0.3)

        timestamp_sec = frame_idx / fps
        active_tracks = tracker.update(dets, frame_idx, timestamp_sec)

        # Ekstrak truk untuk input PhaseClassifier
        truck_classes = ["haul_truck", "truck", "dump_truck"]
        truck_bboxes = [t["bbox"] for t in active_tracks if t["class_name"] in truck_classes]

        # Hanya save tiap N frame agar tidak duplikat identik
        if frame_idx % args.skip != 0:
            # Tetap klasifikasi agar state track tidak putus, tapi abaikan simpan crop
            for trk in active_tracks:
                if trk["class_name"] == "excavator":
                    phase_classifier.classify(
                        trk["track_id"], trk["bbox"], timestamp_sec, truck_bboxes
                    )
            continue

        # 2. Extract crops
        for trk in active_tracks:
            if trk["class_name"] != "excavator":
                continue

            phase = phase_classifier.classify(
                trk["track_id"], trk["bbox"], timestamp_sec, truck_bboxes
            )
            crop = crop_with_padding(frame, trk["bbox"])

            if crop is not None and phase in saved_count:
                # Filename encode original rule-based label for baseline eval
                filename = f"{phase}_{video_name}_f{frame_idx:05d}_trk{trk['track_id']}.jpg"
                filepath = os.path.join(OUTPUT_DIR, phase, filename)
                cv2.imwrite(filepath, crop)
                saved_count[phase] += 1

        if frame_idx % 100 == 0:
            print(f"Frame {frame_idx} | Saved: {saved_count}")

    cap.release()
    print("--- Selesai ---")
    print(f"Total tersimpan: {saved_count} (Waktu: {time.time()-start_time:.1f}s)")
    print(f"Cek folder: {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
