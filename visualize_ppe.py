"""Visualisasi PPE Detection (Minggu 4) — render bounding box helm & rompi ke video.

Alur: vehicle detector cari person -> crop -> PPE detector -> gambar box PPE.
Warna: HIJAU = APD OK (hardhat/safety_vest), MERAH = pelanggaran (no_hardhat/no_vest).
"""
import sys
import cv2

sys.path.insert(0, "services/edge-inference")
from app.detector import YOLOONNXDetector
from app.ppe_detector import PPEDetector
from app.tracker import Tracker

VIDEO_IN = "data/videos/mining_sample.mp4"
VEHICLE_MODEL = "models/yolo26_mining.onnx"
PPE_MODEL = "models/ppe_detector.onnx"
VIDEO_OUT = "data/output/ppe_demo.mp4"
MAX_SECONDS = 25  # batasi durasi render agar cepat & pas untuk klip demo

# Warna per kategori (BGR)
COLOR_OK = (113, 204, 46)       # hijau -> APD dipakai
COLOR_VIOLATION = (60, 76, 231)  # merah -> pelanggaran
COLOR_PERSON = (156, 156, 156)   # abu -> box person

VIOLATION = {"no_hardhat", "no_safety_vest"}


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", type=str, default=VIDEO_IN, help="Path ke video input")
    args = parser.parse_args()

    detector = YOLOONNXDetector()
    detector.load(VEHICLE_MODEL)
    ppe = PPEDetector()
    ppe.load(PPE_MODEL)
    tracker = Tracker(min_hits=3, max_missed=15)

    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    max_frames = int(fps * MAX_SECONDS)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(VIDEO_OUT, fourcc, fps, (w, h))

    print(f"Merender {VIDEO_OUT} (maks {MAX_SECONDS}s)...")
    frame_idx = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret or frame_idx >= max_frames:
            break
        frame_idx += 1
        ts = frame_idx / fps

        detections = detector.detect(frame, conf_threshold=0.3)
        tracks = tracker.update(detections, frame_idx, ts)

        for trk in tracks:
            if trk["class_name"] != "person":
                continue
            x1, y1, x2, y2 = [int(v) for v in trk["bbox"]]
            pad = 10
            cx1, cy1 = max(0, x1 - pad), max(0, y1 - pad)
            cx2, cy2 = min(w, x2 + pad), min(h, y2 + pad)
            if cx2 - cx1 < 2 or cy2 - cy1 < 2:
                continue

            # Box person (abu tipis)
            cv2.rectangle(frame, (x1, y1), (x2, y2), COLOR_PERSON, 1)
            cv2.putText(frame, f"person #{trk['track_id']}", (x1, y1 - 6),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_PERSON, 1)

            # PPE detection pada crop
            crop = frame[cy1:cy2, cx1:cx2]
            ppe_dets = ppe.detect(crop, conf_threshold=0.4)
            for d in ppe_dets:
                if d.class_name == "person":
                    continue
                # Koordinat PPE relatif crop -> geser ke koordinat frame penuh
                px1 = int(d.bbox[0]) + cx1
                py1 = int(d.bbox[1]) + cy1
                px2 = int(d.bbox[2]) + cx1
                py2 = int(d.bbox[3]) + cy1
                color = COLOR_VIOLATION if d.class_name in VIOLATION else COLOR_OK
                cv2.rectangle(frame, (px1, py1), (px2, py2), color, 2)
                label = f"{d.class_name} {d.confidence:.2f}"
                cv2.putText(frame, label, (px1, py1 - 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        out.write(frame)
        if frame_idx % 50 == 0:
            print(f"  frame {frame_idx}/{max_frames}")

    cap.release()
    out.release()
    print(f"Selesai! Video: {VIDEO_OUT}")


if __name__ == "__main__":
    main()
