"""Eval Head-to-Head Phase Classifier: Rule-based vs ML — MineTrack AI (F5 / Fase 2).

Mengukur AKURASI kedua classifier pada **val split yang IDENTIK & JUJUR**, agar
angka bisa diaudit ulang kapan pun (bukan klaim di BUILD_LOG saja).

Kunci metodologi (mencegah angka menyesatkan):
  1. SPLIT PER-TRACK, bukan per-frame. Frame bertetangga dalam 1 track ekskavator
     hampir identik; split acak per-frame membocorkan crop mirip ke train & val
     → val acc palsu. Di sini split dikelompokkan per '<video>#<track_id>' dengan
     seed 42 — REPLIKA PERSIS logika notebooks/train_phase_classifier.ipynb.
  2. Rule-based & ML dinilai pada SUBSET val yang sama persis (apple-to-apple).
  3. ML dievaluasi PER-FRAME tanpa temporal smoothing (track_id unik tiap gambar)
     agar sebanding dengan cara notebook menghitung val accuracy.

Sumber prediksi:
  - Rule-based : prefix nama file crop (label heuristik dibekukan saat ekstraksi
                 oleh tools/extract_phase_dataset.py — pola '{phase}_...').
  - ML         : inferensi ONNX asli via MLPhaseClassifier (preprocess + softmax),
                 sama seperti jalur produksi edge-inference.

Menjalankan:
  python tools/eval_phase_head_to_head.py
  python tools/eval_phase_head_to_head.py --model models/phase_classifier.onnx \
      --dataset data/phase_dataset --val-frac 0.2 --seed 42
"""
import argparse
import os
import pathlib
import re
import sys

import cv2
import numpy as np

# torch dipakai HANYA untuk mereplikasi urutan acak split notebook secara identik.
try:
    import torch
except ImportError:  # pragma: no cover
    torch = None

# Pastikan package `app` edge-inference bisa diimpor saat dijalankan dari root repo.
_EDGE_DIR = pathlib.Path(__file__).parent.parent / "services" / "edge-inference"
sys.path.insert(0, str(_EDGE_DIR))

from app.phase_classifier_ml import MLPhaseClassifier  # noqa: E402

# Kelas urut alfabetis — SAMA dengan torchvision.datasets.ImageFolder.
CLASSES = ["digging", "dumping", "idle", "swing"]
CLASS_IDX = {c: i for i, c in enumerate(CLASSES)}

# Pola nama file crop: '{phase}_{video}_f{frame:05d}_trk{track_id}.jpg'
_TRK = re.compile(r"_trk(\d+)\.jpg$")
_VID = re.compile(r"^(?:digging|dumping|idle|swing)_(.+)_f\d+_trk\d+\.jpg$")

def track_key(filename: str) -> str:
    """Kunci grup unik per track ekskavator: '<video>#<track_id>'.

    Fallback ke nama file utuh bila pola tak cocok (aman: jadi grup sendiri).
    HARUS identik dengan fungsi di notebook agar split-nya sama persis.
    """
    mv = _VID.match(filename)
    mt = _TRK.search(filename)
    if mv and mt:
        return f"{mv.group(1)}#{mt.group(1)}"
    return filename

def collect_samples(dataset_dir: str) -> list[tuple[str, str]]:
    """Kumpulkan (path, actual_label) meniru urutan ImageFolder (alfabetis)."""
    samples: list[tuple[str, str]] = []
    for label in CLASSES:  # alfabetis, seperti ImageFolder
        folder = os.path.join(dataset_dir, label)
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            if fn.endswith(".jpg"):
                samples.append((os.path.join(folder, fn), label))
    return samples

def val_indices(samples: list[tuple[str, str]], val_frac: float, seed: int) -> list[int]:
    """Replika split PER-TRACK notebook → kembalikan indeks sampel milik val.

    Memakai torch.randperm(seed) agar urutan acak grup identik dengan notebook.
    """
    groups: dict[str, list[int]] = {}
    for i, (path, _label) in enumerate(samples):
        groups.setdefault(track_key(os.path.basename(path)), []).append(i)

    group_keys = sorted(groups.keys())
    if torch is not None:
        g = torch.Generator().manual_seed(seed)
        perm = torch.randperm(len(group_keys), generator=g).tolist()
    else:
        # Fallback deterministik bila torch absen (urutan beda dari notebook,
        # tetap valid sebagai split jujur — hanya tak identik byte-per-byte).
        rng = np.random.default_rng(seed)
        perm = list(rng.permutation(len(group_keys)))
    group_keys = [group_keys[i] for i in perm]

    split = int((1.0 - val_frac) * len(group_keys))
    val_groups = group_keys[split:]
    return [i for k in val_groups for i in groups[k]]

def _blank_confusion() -> np.ndarray:
    return np.zeros((len(CLASSES), len(CLASSES)), dtype=int)

def eval_rule_based(samples: list[tuple[str, str]], val_idx: list[int]) -> dict:
    """Akurasi rule-based: prediksi = prefix nama file (label heuristik beku)."""
    conf = _blank_confusion()
    correct = total = 0
    for i in val_idx:
        path, actual = samples[i]
        pred = os.path.basename(path).split("_")[0]
        if pred not in CLASS_IDX:
            continue
        conf[CLASS_IDX[actual]][CLASS_IDX[pred]] += 1
        total += 1
        correct += int(pred == actual)
    return _summarize("Rule-based (heuristik bbox)", conf, correct, total)

def eval_ml(model_path: str, samples: list[tuple[str, str]], val_idx: list[int]) -> dict:
    """Akurasi ML: inferensi ONNX asli, per-frame (tanpa temporal smoothing)."""
    clf = MLPhaseClassifier()
    clf.load(model_path)

    conf = _blank_confusion()
    correct = total = 0
    for n, i in enumerate(val_idx):
        path, actual = samples[i]
        crop = cv2.imread(path)
        if crop is None:
            continue
        h, w = crop.shape[:2]
        # track_id unik per gambar → deque smoothing berisi 1 item → no-op (per-frame).
        pred, _conf = clf.classify(
            track_id=1_000_000 + n,
            exc_bbox=(0.0, 0.0, float(w), float(h)),
            timestamp_sec=0.0,
            frame=crop,
            truck_bboxes=None,
        )
        if pred not in CLASS_IDX:
            continue
        conf[CLASS_IDX[actual]][CLASS_IDX[pred]] += 1
        total += 1
        correct += int(pred == actual)
    return _summarize("ML (MobileNet ONNX)", conf, correct, total)

def _summarize(label: str, conf: np.ndarray, correct: int, total: int) -> dict:
    return {
        "label": label,
        "accuracy": (correct / total) if total else 0.0,
        "correct": correct,
        "total": total,
        "confusion": conf,
    }

def _print_report(r: dict) -> None:
    print(f"\n### {r['label']}")
    print(f"Akurasi: {r['accuracy']:.1%} ({r['correct']}/{r['total']})")
    print("Confusion Matrix (actual \\ pred):")
    print("actual\\pred".ljust(12) + "".join(c[:8].rjust(9) for c in CLASSES))
    conf = r["confusion"]
    for i, c in enumerate(CLASSES):
        support = conf[i].sum()
        recall = 100 * conf[i][i] / support if support else 0.0
        row = c.ljust(12) + "".join(str(conf[i][j]).rjust(9) for j in range(len(CLASSES)))
        print(row + f"  | recall {recall:5.1f}% (n={support})")

def main() -> None:
    parser = argparse.ArgumentParser(description="Eval head-to-head Rule-based vs ML Phase Classifier")
    parser.add_argument("--dataset", default="data/phase_dataset")
    parser.add_argument("--model", default="models/phase_classifier.onnx")
    parser.add_argument("--val-frac", type=float, default=0.2, help="Fraksi grup untuk val (default 0.2)")
    parser.add_argument("--seed", type=int, default=42, help="Seed split (harus 42 agar identik notebook)")
    args = parser.parse_args()

    if not os.path.isdir(args.dataset):
        print(f"ERROR: dataset {args.dataset} tidak ditemukan.")
        raise SystemExit(1)

    samples = collect_samples(args.dataset)
    if not samples:
        print(f"ERROR: tidak ada crop .jpg di {args.dataset}.")
        raise SystemExit(1)

    val_idx = val_indices(samples, args.val_frac, args.seed)
    print("=== Eval Head-to-Head Phase Classifier (val split per-track, anti-leakage) ===")
    print(f"Dataset  : {args.dataset} ({len(samples)} crop total)")
    print(f"Val split: {len(val_idx)} crop | seed={args.seed} | val_frac={args.val_frac}")
    if torch is None:
        print("Peringatan: torch tak tersedia — urutan split TIDAK identik notebook (tetap jujur).")

    results = [eval_rule_based(samples, val_idx)]
    if os.path.exists(args.model):
        results.append(eval_ml(args.model, samples, val_idx))
    else:
        print(f"\nPeringatan: model ML {args.model} tidak ada — lewati eval ML.")

    for r in results:
        _print_report(r)

    if len(results) == 2:
        rule, ml = results
        print("\n--- Ringkasan ---")
        print(f"Rule-based : {rule['accuracy']:.1%}")
        print(f"ML         : {ml['accuracy']:.1%}")
        if rule["accuracy"] > 0:
            print(f"ML {ml['accuracy'] / rule['accuracy']:.2f}x akurasi rule-based pada val split yang sama.")

if __name__ == "__main__":
    main()
