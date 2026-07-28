"""Komparasi Kuantitatif Phase Classifier: Rule-based vs ML (F5 / Fase 2).

Membandingkan DUA implementasi phase classifier pada dimensi yang jujur dapat
diukur: **latency & throughput (FPS) inferensi per-call** di CPU edge.

KENAPA BUKAN AKURASI DI SINI:
  Model ML saat ini memakai *random weights* (lihat tools/generate_dummy_phase_model.py)
  sehingga prediksinya belum bermakna — membandingkan akurasi akan menyesatkan.
  Yang SUDAH nyata & relevan untuk keputusan engineering adalah BIAYA komputasi:
  di edge device CPU-terbatas, MobileNet+ONNX jelas lebih mahal daripada heuristik
  geometri bbox. Angka inilah bahan cerita "kapan deep learning layak dipakai".
  (Akurasi rule-based diukur terpisah di tools/eval_baseline_heuristic.py.)

Metodologi:
  - Ambil crop ekskavator nyata dari data/phase_dataset (hasil ekstraksi).
  - Rule-based  : classify(track_id, bbox, ts, truck_bboxes)   -> geometri murni.
  - ML          : classify(track_id, bbox, ts, frame, trucks)  -> preprocess+ONNX.
  - Warm-up lalu ukur N iterasi; laporkan mean/median latency + throughput.

Menjalankan:
  python tools/benchmark_phase_classifier.py
  python tools/benchmark_phase_classifier.py --iterations 500 --model models/dummy_phase_classifier.onnx
"""
import argparse
import os
import pathlib
import statistics
import sys
import time

import cv2
import numpy as np

# Pastikan package `app` edge-inference bisa diimpor saat dijalankan dari root repo.
_EDGE_DIR = pathlib.Path(__file__).parent.parent / "services" / "edge-inference"
sys.path.insert(0, str(_EDGE_DIR))

from app.phase_classifier import PhaseClassifier  # noqa: E402
from app.phase_classifier_ml import MLPhaseClassifier  # noqa: E402

DEFAULT_RULES = "config/phase_rules.yaml"
DEFAULT_MODEL = "models/dummy_phase_classifier.onnx"
DEFAULT_DATASET = "data/phase_dataset"

def load_sample_crops(dataset_dir: str, limit: int = 200) -> list[np.ndarray]:
    """Muat sejumlah crop ekskavator nyata dari dataset untuk beban benchmark."""
    crops: list[np.ndarray] = []
    if not os.path.isdir(dataset_dir):
        return crops
    for phase in ("digging", "dumping", "idle", "swing"):
        folder = os.path.join(dataset_dir, phase)
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            if not fn.endswith(".jpg"):
                continue
            img = cv2.imread(os.path.join(folder, fn))
            if img is not None:
                crops.append(img)
            if len(crops) >= limit:
                return crops
    return crops

def _percentile(values: list[float], pct: float) -> float:
    """Persentil sederhana (0-100) tanpa dependency numpy pada list latency."""
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * (pct / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)

def bench_rule_based(rules_path: str, crops: list[np.ndarray], iterations: int) -> dict:
    """Ukur latency classifier rule-based (geometri bbox murni)."""
    clf = PhaseClassifier(rules_path)
    # bbox sintetis yang mewakili ukuran crop tiap iterasi; truk statis untuk cek dumping.
    truck_bboxes = [(50.0, 50.0, 150.0, 150.0)]

    latencies: list[float] = []
    for i in range(iterations):
        crop = crops[i % len(crops)]
        h, w = crop.shape[:2]
        bbox = (0.0, 0.0, float(w), float(h))
        # ts naik agar durasi fase realistis; track_id bervariasi agar state tak menumpuk.
        t0 = time.perf_counter()
        clf.classify(track_id=i % 8, exc_bbox=bbox, timestamp_sec=i * 0.1, truck_bboxes=truck_bboxes)
        latencies.append((time.perf_counter() - t0) * 1000.0)  # ms
    return _summarize("Rule-based (heuristik bbox)", latencies)

def bench_ml(model_path: str, crops: list[np.ndarray], iterations: int) -> dict:
    """Ukur latency classifier ML (preprocess + inferensi ONNX MobileNet)."""
    clf = MLPhaseClassifier()
    clf.load(model_path)

    # Frame sintetis cukup besar; bbox menandai area seukuran crop yang ditempel.
    truck_bboxes = [(50.0, 50.0, 150.0, 150.0)]

    # Warm-up (ONNX Runtime meng-optimasi graph di call pertama) — tidak dihitung.
    warm = crops[0]
    fh, fw = warm.shape[:2]
    for _ in range(5):
        clf.classify(0, (0.0, 0.0, float(fw), float(fh)), 0.0, warm, truck_bboxes)
    clf.reset()

    latencies: list[float] = []
    for i in range(iterations):
        crop = crops[i % len(crops)]
        h, w = crop.shape[:2]
        bbox = (0.0, 0.0, float(w), float(h))
        t0 = time.perf_counter()
        clf.classify(track_id=i % 8, exc_bbox=bbox, timestamp_sec=i * 0.1, frame=crop, truck_bboxes=truck_bboxes)
        latencies.append((time.perf_counter() - t0) * 1000.0)  # ms
    return _summarize("ML (MobileNet ONNX)", latencies)

def _summarize(label: str, latencies: list[float]) -> dict:
    mean_ms = statistics.mean(latencies)
    return {
        "label": label,
        "n": len(latencies),
        "mean_ms": mean_ms,
        "median_ms": statistics.median(latencies),
        "p95_ms": _percentile(latencies, 95),
        "throughput_fps": (1000.0 / mean_ms) if mean_ms > 0 else float("inf"),
    }

def _print_row(r: dict) -> None:
    print(
        f"  {r['label']:<26} | "
        f"mean {r['mean_ms']:8.3f} ms | "
        f"median {r['median_ms']:8.3f} ms | "
        f"p95 {r['p95_ms']:8.3f} ms | "
        f"{r['throughput_fps']:9.1f} calls/s"
    )

def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Rule-based vs ML Phase Classifier")
    parser.add_argument("--rules", default=DEFAULT_RULES)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--dataset", default=DEFAULT_DATASET)
    parser.add_argument("--iterations", type=int, default=300)
    parser.add_argument("--max-crops", type=int, default=200, help="Jumlah crop dimuat sebagai beban")
    args = parser.parse_args()

    crops = load_sample_crops(args.dataset, limit=args.max_crops)
    if not crops:
        # Fallback: tanpa dataset, pakai crop sintetis agar benchmark tetap jalan.
        print(f"Peringatan: dataset {args.dataset} kosong/absen — memakai crop sintetis.")
        crops = [(np.random.rand(120, 120, 3) * 255).astype("uint8") for _ in range(50)]
    print(f"Beban benchmark: {len(crops)} crop | {args.iterations} iterasi per classifier\n")

    results = []
    results.append(bench_rule_based(args.rules, crops, args.iterations))
    if os.path.exists(args.model):
        results.append(bench_ml(args.model, crops, args.iterations))
    else:
        print(f"Peringatan: model ML {args.model} tidak ada — lewati benchmark ML.")
        print("           Jalankan dulu: python tools/generate_dummy_phase_model.py\n")

    print("=== Hasil Komparasi Latency Phase Classifier ===")
    for r in results:
        _print_row(r)

    # Rasio biaya bila kedua classifier diukur.
    if len(results) == 2:
        rule, ml = results[0], results[1]
        factor = ml["mean_ms"] / rule["mean_ms"] if rule["mean_ms"] > 0 else float("inf")
        print("\n--- Interpretasi ---")
        print(f"ML ~{factor:.0f}x lebih mahal per-call dibanding rule-based di CPU ini.")
        print("Rule-based murah & deterministik → default MVP edge yang tepat.")
        print("Naik ke ML hanya layak bila akurasi heuristik terbukti mentok pada")
        print("kasus sulit (mis. swing vs digging ambigu) — cost-benefit, bukan tren.")

if __name__ == "__main__":
    main()
