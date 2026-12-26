"""Regression test dua tingkat untuk benchmark BI Agent (F6).

Tingkat 1 — SELALU jalan (tanpa LLM, CI-safe):
  - Validasi schema `benchmark.yaml` (field wajib, kategori valid).
  - Jalankan tiap `sql_ground_truth` atas DB demo (read-only) dan pastikan
    hasilnya == `expected_value`. Ini MENGUNCI kebenaran ground truth: jika DB
    demo di-regenerate dan sebuah angka bergeser, test ini gagal lebih dulu —
    sebelum menyalahkan agent LLM.

Tingkat 2 — hanya jika GEMINI_API_KEY tersedia (skip di CI):
  - Jalankan agent LangByte atas seluruh benchmark, hitung akurasi, assert
    >= AMBANG. Logika skoring diimpor dari eval/run_benchmark.py (single source).

Menjalankan:
  pytest services/bi-agent/tests/test_benchmark.py -v
"""

import os
import pathlib
import sqlite3

import pytest
import yaml

_HERE = pathlib.Path(__file__).parent
_REPO = _HERE.parent.parent.parent
BENCHMARK_PATH = _HERE / "benchmark.yaml"
DEMO_DB_PATH = _REPO / "data" / "db" / "minetrack.db"

VALID_CATEGORIES = {"numeric", "out_of_scope"}
ACCURACY_THRESHOLD = 0.80  # PRD F6: >= 8/10


def _load_benchmark() -> list[dict]:
    with open(BENCHMARK_PATH) as f:
        data = yaml.safe_load(f)
    return data.get("questions", [])


def _numeric_items() -> list[dict]:
    return [q for q in _load_benchmark() if q.get("category") == "numeric"]


def _ro_conn() -> sqlite3.Connection:
    """Koneksi read-only ke DB demo (mirror guardrail agent)."""
    uri = f"file:{DEMO_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ----------------------------- Tingkat 1 -----------------------------


def test_benchmark_file_exists_and_nonempty():
    """benchmark.yaml ada dan berisi pertanyaan (bukan stub kosong lagi)."""
    questions = _load_benchmark()
    assert len(questions) >= 50, f"harusnya >= 50 pertanyaan, ada {len(questions)}"


def test_benchmark_schema_valid():
    """Tiap item punya field wajib & kategori valid; id unik."""
    questions = _load_benchmark()
    ids = []
    for q in questions:
        assert "id" in q, f"item tanpa id: {q}"
        assert "question" in q and q["question"].strip(), f"item {q.get('id')} tanpa question"
        assert q.get("category") in VALID_CATEGORIES, (
            f"item {q['id']} kategori tidak valid: {q.get('category')}"
        )
        ids.append(q["id"])
        if q["category"] == "numeric":
            assert q.get("sql_ground_truth"), f"item {q['id']} numeric tanpa sql_ground_truth"
            assert "expected_value" in q, f"item {q['id']} numeric tanpa expected_value"
    assert len(ids) == len(set(ids)), "id benchmark harus unik"


def test_benchmark_has_out_of_scope_cases():
    """Ada pertanyaan out-of-scope untuk menguji penolakan (PRD F6 AC-2)."""
    oos = [q for q in _load_benchmark() if q.get("category") == "out_of_scope"]
    assert len(oos) >= 2, "minimal 2 pertanyaan out-of-scope"


@pytest.mark.skipif(not DEMO_DB_PATH.exists(), reason="DB demo tidak ada")
@pytest.mark.parametrize("item", _numeric_items(), ids=lambda q: f"q{q['id']}")
def test_ground_truth_sql_matches_expected(item):
    """Jalankan sql_ground_truth atas DB demo → harus == expected_value.

    Mengunci ground truth tanpa LLM. Ini yang berjalan di CI.
    """
    conn = _ro_conn()
    try:
        row = conn.execute(item["sql_ground_truth"]).fetchone()
    finally:
        conn.close()

    assert row is not None, f"query item {item['id']} tidak mengembalikan baris"
    actual = row[0]
    expected = item["expected_value"]

    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        tol = item.get("tolerance", 0)
        assert actual == pytest.approx(expected, abs=tol), (
            f"item {item['id']}: SQL={actual} expected={expected} (tol={tol})"
        )
    else:
        assert str(actual) == str(expected), (
            f"item {item['id']}: SQL={actual!r} expected={expected!r}"
        )


# ----------------------------- Tingkat 2 -----------------------------


@pytest.mark.skipif(
    not os.environ.get("GEMINI_API_KEY"),
    reason="GEMINI_API_KEY tidak tersedia — lewati eval akurasi LLM (CI-safe)",
)
def test_agent_accuracy_meets_threshold():
    """Jalankan agent atas seluruh benchmark, assert akurasi >= ambang.

    Hanya jalan lokal/nightly saat API key tersedia.
    """
    # Import di dalam test agar tidak memaksa dependency LLM saat tingkat-1 saja.
    import sys

    sys.path.insert(0, str(_REPO / "services" / "bi-agent" / "eval"))
    from run_benchmark import run_benchmark  # noqa: E402

    summary = run_benchmark(str(BENCHMARK_PATH), str(DEMO_DB_PATH))
    assert summary["accuracy"] >= ACCURACY_THRESHOLD, (
        f"akurasi {summary['accuracy']:.0%} < ambang {ACCURACY_THRESHOLD:.0%}"
    )
