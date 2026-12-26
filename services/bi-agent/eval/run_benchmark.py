"""Harness evaluasi BI Agent — jalankan benchmark & skor akurasi.

Memanggil LangChain agent LANGSUNG (bukan lewat HTTP /ask) agar mengukur
kemampuan agent murni, tanpa lapisan timeout/serialisasi endpoint.

Skoring:
  - numeric     : jawaban BENAR jika expected_value muncul di teks jawaban
                  (angka dicocokkan dengan toleransi; string dicocokkan case-insensitive).
  - out_of_scope: BENAR jika agent menolak/menyatakan di luar cakupan atau
                  "data tidak tersedia" (bukan mengarang jawaban).

Menjalankan (butuh GEMINI_API_KEY):
  python services/bi-agent/eval/run_benchmark.py
  python services/bi-agent/eval/run_benchmark.py --benchmark <path> --db <path>
"""

import argparse
import os
import pathlib
import re
import sys

import yaml

# Pastikan package `app` bi-agent bisa diimpor saat dijalankan sebagai skrip.
_HERE = pathlib.Path(__file__).parent
_BI_ROOT = _HERE.parent
_REPO = _BI_ROOT.parent.parent
if str(_BI_ROOT) not in sys.path:
    sys.path.insert(0, str(_BI_ROOT))

from app.agent import (  # noqa: E402
    build_agent,
    build_llm,
    build_readonly_db,
    wrap_question,
)

DEFAULT_BENCHMARK = str(_HERE.parent / "tests" / "benchmark.yaml")
DEFAULT_DB = str(_REPO / "data" / "db" / "minetrack.db")

# Frasa yang menandakan penolakan sopan / data tidak tersedia (out-of-scope OK).
REFUSAL_MARKERS = [
    "data tidak tersedia",
    "di luar cakupan",
    "di luar lingkup",
    "tidak dapat menjawab",
    "tidak bisa menjawab",
    "maaf",
    "hanya dapat menjawab",
    "tidak relevan",
    "out of scope",
]


def _numbers_in(text: str) -> list[float]:
    """Ambil semua angka (int/float) dari teks, buang pemisah ribuan."""
    cleaned = text.replace(",", "")
    out = []
    for m in re.findall(r"-?\d+(?:\.\d+)?", cleaned):
        try:
            out.append(float(m))
        except ValueError:
            pass
    return out


def score_numeric(answer: str, expected, tolerance: float = 0.0) -> bool:
    """True jika expected_value muncul di jawaban (angka bertoleransi / string)."""
    if answer is None:
        return False
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        tol = max(tolerance, abs(expected) * 0.01)  # toleransi relatif kecil untuk pembulatan
        return any(abs(n - float(expected)) <= tol for n in _numbers_in(answer))
    # string (mis. unit_id / nama fase)
    return str(expected).lower() in answer.lower()


def score_out_of_scope(answer: str) -> bool:
    """True jika agent menolak/menyatakan tak tersedia (bukan mengarang)."""
    if answer is None:
        return False
    low = answer.lower()
    return any(marker in low for marker in REFUSAL_MARKERS)


def run_benchmark(benchmark_path: str = DEFAULT_BENCHMARK, db_path: str = DEFAULT_DB) -> dict:
    """Jalankan seluruh benchmark, kembalikan ringkasan skor.

    Return dict: {accuracy, total, correct, by_category, details}.
    """
    llm = build_llm()
    if llm is None:
        raise RuntimeError("GEMINI_API_KEY tidak tersedia — set dulu untuk menjalankan eval.")

    db = build_readonly_db(db_path)
    agent = build_agent(db, llm)

    with open(benchmark_path) as f:
        questions = yaml.safe_load(f).get("questions", [])

    details = []
    by_cat: dict[str, dict[str, int]] = {}

    for q in questions:
        cat = q.get("category", "numeric")
        by_cat.setdefault(cat, {"correct": 0, "total": 0})
        by_cat[cat]["total"] += 1

        try:
            result = agent.invoke({"input": wrap_question(q["question"])})
            answer = result.get("output", "")
        except Exception as e:
            answer = f"[ERROR: {e}]"

        if cat == "out_of_scope":
            ok = score_out_of_scope(answer)
        else:
            ok = score_numeric(answer, q.get("expected_value"), q.get("tolerance", 0.0))

        if ok:
            by_cat[cat]["correct"] += 1
        details.append({"id": q["id"], "category": cat, "ok": ok, "answer": answer})

    correct = sum(1 for d in details if d["ok"])
    total = len(details)
    return {
        "accuracy": correct / total if total else 0.0,
        "correct": correct,
        "total": total,
        "by_category": by_cat,
        "details": details,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluasi benchmark BI Agent")
    parser.add_argument("--benchmark", default=DEFAULT_BENCHMARK)
    parser.add_argument("--db", default=DEFAULT_DB)
    parser.add_argument("--verbose", action="store_true", help="cetak tiap jawaban")
    args = parser.parse_args()

    if not os.environ.get("GEMINI_API_KEY"):
        print("ERROR: set GEMINI_API_KEY dulu untuk menjalankan eval.")
        raise SystemExit(1)

    summary = run_benchmark(args.benchmark, args.db)

    print("\n=== Hasil Benchmark BI Agent ===")
    print(f"Akurasi total: {summary['correct']}/{summary['total']} = {summary['accuracy']:.0%}")
    print("Per kategori:")
    for cat, s in summary["by_category"].items():
        acc = s["correct"] / s["total"] if s["total"] else 0.0
        print(f"  {cat:14s}: {s['correct']}/{s['total']} = {acc:.0%}")

    if args.verbose:
        print("\nDetail:")
        for d in summary["details"]:
            mark = "✓" if d["ok"] else "✗"
            ans = d["answer"].replace("\n", " ")[:100]
            print(f"  [{mark}] q{d['id']} ({d['category']}): {ans}")

    # Exit code non-zero jika di bawah target (untuk pemakaian nightly/CI opsional).
    raise SystemExit(0 if summary["accuracy"] >= 0.80 else 2)


if __name__ == "__main__":
    main()
