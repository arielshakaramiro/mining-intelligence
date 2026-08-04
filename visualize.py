"""Visualisasi Fleet Tracking — render bounding box + track ID ke video (mandiri).

Alur: vehicle detector + excavator detector -> tracker -> gambar box berwarna per
track ID. Berdiri sendiri (tidak butuh JSON eksternal) agar bisa dipanggil oleh
pipeline auto-render saat upload. Output: data/output/tracked_mining.mp4
(nama feed "tracking" di Live Feed dashboard).

Menjalankan:
  python visualize.py
  python visualize.py --video data/videos/mining_sample.mp4
"""
import argparse
import sys
import cv2

sys.path.insert(0, "services/edge-inference")
from app.detector import YOLOONNXDetector
from app.excavator_detector import ExcavatorDetector
from app.tracker import Tracker

VIDEO_IN = "data/videos/mining_sample.mp4"
VEHICLE_MODEL = "models/yolo26_mining.onnx"
EXC_MODEL = "models/excavator.onnx"
VIDEO_OUT = "data/output/tracked_mining.mp4"
MAX_SECONDS = 30
OUT_WIDTH = 960


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", type=str, default=VIDEO_IN, help="Path ke video input")
    args = parser.parse_args()

    vd = YOLOONNXDetector(); vd.load(VEHICLE_MODEL)
    ed = ExcavatorDetector(); ed.load(EXC_MODEL)
    tracker = Tracker(min_hits=3, max_missed=30)

    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out_w = OUT_WIDTH
    out_h = int(OUT_WIDTH * h / w)
    max_frames = int(fps * MAX_SECONDS)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(VIDEO_OUT, fourcc, fps, (out_w, out_h))

    print(f"Merender {VIDEO_OUT} (maks {MAX_SECONDS}s, {out_w}x{out_h})...")
    frame_idx = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret or frame_idx >= max_frames:
            break
        frame_idx += 1
        ts = frame_idx / fps

        dets = vd.detect(frame, conf_threshold=0.3) + ed.detect(frame, conf_threshold=0.3)
        tracks = tracker.update(dets, frame_idx, ts)

        disp = cv2.resize(frame, (out_w, out_h))
        sx, sy = out_w / w, out_h / h

        for t in tracks:
            x1, y1, x2, y2 = t["bbox"]
            dx1, dy1, dx2, dy2 = int(x1*sx), int(y1*sy), int(x2*sx), int(y2*sy)
            tid = t["track_id"]
            # Warna konsisten per track ID
            color = ((tid * 37) % 255, (tid * 83) % 255, (tid * 149) % 255)
            cv2.rectangle(disp, (dx1, dy1), (dx2, dy2), color, 2)
            label = f"{t['class_name']} #{tid}"
            cv2.putText(disp, label, (dx1, dy1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        out.write(disp)
        if frame_idx % 50 == 0:
            print(f"  frame {frame_idx}/{max_frames}")

    cap.release()
    out.release()
    print(f"Selesai! Video: {VIDEO_OUT}")


if __name__ == "__main__":
    main()
