"""Visualisasi Phase Classification (Minggu 8 & Fase 2 ML) — render label fase ke video.

Alur: excavator detector → track → PhaseClassifier (rule-based/ML) →
gambar bbox + label fase berwarna. Warna per fase:
  digging=oranye, swing=biru, dumping=hijau, idle=abu.

Menjalankan:
  python visualize_phase.py                        (Rule-based fallback)
  USE_ML=1 python visualize_phase.py               (ML MobileNet)
"""
import argparse
import os
import sys
import cv2

sys.path.insert(0, "services/edge-inference")
from app.detector import YOLOONNXDetector
from app.excavator_detector import ExcavatorDetector
from app.tracker import Tracker
from app.phase_classifier import PhaseClassifier
from app.phase_classifier_ml import MLPhaseClassifier

VIDEO_IN = "data/videos/excavator_loading_dump_truck_4.mp4"
VEHICLE_MODEL = "models/yolo26_mining.onnx"
EXC_MODEL = "models/excavator.onnx"
PHASE_RULES = "config/phase_rules.yaml"
PHASE_ML_MODEL = "models/phase_classifier.onnx"
VIDEO_OUT = "data/output/phase_demo.mp4"
MAX_SECONDS = 30
OUT_WIDTH = 960  # downscale agar ringan & cepat

PHASE_COLORS = {  # BGR
    "digging": (0, 165, 255),    # oranye
    "swing":   (255, 160, 40),   # biru
    "dumping": (113, 204, 46),   # hijau
    "idle":    (150, 150, 150),  # abu
}
TRUCK_CLASSES = {"haul_truck", "truck", "dump_truck"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--use-ml", action="store_true", help="Gunakan ML Phase Classifier")
    parser.add_argument("--video", type=str, default=VIDEO_IN, help="Path ke video input")
    args = parser.parse_args()

    use_ml = args.use_ml or os.environ.get("USE_ML", "0") == "1"

    vd = YOLOONNXDetector(); vd.load(VEHICLE_MODEL)
    ed = ExcavatorDetector(); ed.load(EXC_MODEL)
    tracker = Tracker(min_hits=3, max_missed=30)

    if use_ml and os.path.exists(PHASE_ML_MODEL):
        classifier = MLPhaseClassifier()
        classifier.load(PHASE_ML_MODEL)
        out_suffix = "_ml"
        print("Menggunakan MLPhaseClassifier (MobileNetV2)")
    else:
        classifier = PhaseClassifier(PHASE_RULES)
        out_suffix = "_rule"
        print("Menggunakan PhaseClassifier (Rule-based Heuristik)")

    out_file = VIDEO_OUT.replace(".mp4", f"{out_suffix}.mp4")

    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_w = OUT_WIDTH
    out_h = int(OUT_WIDTH * h / w)
    max_frames = int(fps * MAX_SECONDS)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(out_file, fourcc, fps, (out_w, out_h))

    print(f"Merender {out_file} (maks {MAX_SECONDS}s, {out_w}x{out_h})...")
    frame_idx = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret or frame_idx >= max_frames:
            break
        frame_idx += 1
        ts = frame_idx / fps

        dets = vd.detect(frame, conf_threshold=0.3) + ed.detect(frame, conf_threshold=0.3)
        tracks = tracker.update(dets, frame_idx, ts)

        truck_bboxes = [t["bbox"] for t in tracks if t["class_name"] in TRUCK_CLASSES]

        # Resize frame untuk output
        disp = cv2.resize(frame, (out_w, out_h))
        sx, sy = out_w / w, out_h / h

        for t in tracks:
            x1, y1, x2, y2 = t["bbox"]
            dx1, dy1, dx2, dy2 = int(x1*sx), int(y1*sy), int(x2*sx), int(y2*sy)

            if t["class_name"] == "excavator":
                if hasattr(classifier, "session"):
                    phase, conf = classifier.classify(t["track_id"], t["bbox"], ts, frame, truck_bboxes)
                    label = f"EXC-{t['track_id']}: {phase.upper()} ({conf:.2f})"
                else:
                    phase = classifier.classify(t["track_id"], t["bbox"], ts, truck_bboxes)
                    label = f"EXC-{t['track_id']}: {phase.upper()}"

                color = PHASE_COLORS.get(phase, (200, 200, 200))
                cv2.rectangle(disp, (dx1, dy1), (dx2, dy2), color, 3)
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                cv2.rectangle(disp, (dx1, dy1-th-8), (dx1+tw+6, dy1), color, -1)
                cv2.putText(disp, label, (dx1+3, dy1-5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,0), 2)
            elif t["class_name"] in TRUCK_CLASSES:
                cv2.rectangle(disp, (dx1, dy1), (dx2, dy2), (0, 200, 255), 1)
                cv2.putText(disp, "truck", (dx1, dy1-4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,200,255), 1)

        out.write(disp)
        if frame_idx % 50 == 0:
            print(f"  frame {frame_idx}/{max_frames}")

    cap.release()
    out.release()
    print(f"Selesai! Video: {out_file}")


if __name__ == "__main__":
    main()
