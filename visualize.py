import cv2
import json
import os
from collections import defaultdict

VIDEO_IN = "data/videos/sample_1.mp4"
JSON_IN = "data/output/tracking.json"
VIDEO_OUT = "data/output/tracked_sample_1.mp4"

def main():
    if not os.path.exists(VIDEO_IN) or not os.path.exists(JSON_IN):
        print(f"Error: Tidak menemukan video ({VIDEO_IN}) atau JSON ({JSON_IN}).")
        print("Pastikan pipeline main.py sudah dijalankan terlebih dahulu.")
        return

    print("Loading tracking data...")
    with open(JSON_IN, 'r') as f:
        tracks = json.load(f)

    # Group tracks berdasarkan frame_idx agar lookup cepat
    frame_dict = defaultdict(list)
    for t in tracks:
        frame_dict[t["frame_idx"]].append(t)

    cap = cv2.VideoCapture(VIDEO_IN)
    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # Setup Video Writer (mp4v codec)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(VIDEO_OUT, fourcc, fps, (w, h))

    print(f"Mulai merender video ke {VIDEO_OUT} ({total_frames} frames)...")

    frame_idx = 1
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Jika ada data tracking di frame ini, gambar kotaknya
        if frame_idx in frame_dict:
            for obj in frame_dict[frame_idx]:
                x1, y1, x2, y2 = obj["bbox"]
                tid = obj["track_id"]
                cls = obj["class_name"]

                # Buat warna yang konsisten berdasarkan track_id
                color = ((tid * 37) % 255, (tid * 83) % 255, (tid * 149) % 255)

                # Gambar Bounding Box
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)

                # Gambar Teks Label
                label = f"{cls} #{tid}"
                cv2.putText(frame, label, (int(x1), int(y1) - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        out.write(frame)

        if frame_idx % 100 == 0:
            print(f"Rendered {frame_idx}/{total_frames} frames...")

        frame_idx += 1

    cap.release()
    out.release()
    print(f"Selesai! Video hasil tracking tersimpan di: {VIDEO_OUT}")

if __name__ == "__main__":
    main()
