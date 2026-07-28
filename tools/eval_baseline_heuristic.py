"""Evaluasi Baseline Phase Classifier (Rule-based).

Konsep:
1. Skrip `extract_phase_dataset.py` mengekstrak crop dengan label heuristik
   sebagai nama folder AWAL dan disisipkan di nama file: `digging_excavator_f0050.jpg`.
2. Manusia mereview dataset dan MEMINDAHKAN crop yang salah ke folder ground-truth
   yang benar (mis. memindahkan `digging_*.jpg` ke folder `idle/`).
3. Skrip ini membaca struktur dataset yang sudah direview.
   - Ground Truth (Actual) = Nama folder tempat file berada sekarang.
   - Predicted (Rule-based) = Prefix nama file asli.
4. Menghasilkan confusion matrix dan akurasi, mengunci "angka jujur" untuk
   performa heuristik rule-based sebelum naik ke MobileNet.

Menjalankan:
  python tools/eval_baseline_heuristic.py --dataset data/phase_dataset
"""
import argparse
import os
from collections import defaultdict


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="data/phase_dataset")
    args = parser.parse_args()

    if not os.path.exists(args.dataset):
        print(f"Dataset {args.dataset} tidak ditemukan.")
        return

    phases = ["digging", "dumping", "idle", "swing"]

    # confusion[actual][predicted] = count
    confusion = defaultdict(lambda: defaultdict(int))
    total = 0
    correct = 0

    for actual_phase in phases:
        folder = os.path.join(args.dataset, actual_phase)
        if not os.path.exists(folder):
            continue

        for filename in os.listdir(folder):
            if not filename.endswith(".jpg"):
                continue

            # Parse label prediksi dari prefix filename (ditulis oleh extract_phase_dataset.py)
            predicted_phase = filename.split("_")[0]
            if predicted_phase not in phases:
                continue

            confusion[actual_phase][predicted_phase] += 1
            total += 1
            if actual_phase == predicted_phase:
                correct += 1

    if total == 0:
        print("Dataset kosong atau format filename tidak dikenali.")
        return

    print("=== Evaluasi Baseline Phase Classifier (Rule-based) ===")
    print(f"Total sampel : {total}")
    print(f"Akurasi      : {correct/total:.1%} ({correct}/{total})")
    print("\nConfusion Matrix (Actual \\ Predicted):")

    # Header
    print(f"{'':>10}", end="")
    for p in phases:
        print(f"{p:>10}", end="")
    print()

    # Rows
    for actual in phases:
        print(f"{actual:>10}", end="")
        for pred in phases:
            print(f"{confusion[actual][pred]:>10}", end="")
        print()

    print("\nCatatan: Ini adalah akurasi mesin rule-based saat ini, diukur")
    print("setelah manusia mengoreksi foldering dari extract_phase_dataset.py.")

if __name__ == "__main__":
    main()
