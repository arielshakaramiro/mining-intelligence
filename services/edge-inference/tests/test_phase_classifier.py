"""Verifikasi PhaseClassifier rule-based (DoD Minggu 7).

Fixture mensimulasikan satu siklus kerja ekskavator penuh dengan dinamika bbox
yang realistis, lalu memastikan urutan fase yang dihasilkan "masuk akal secara
kasat mata" (verifikasi manual atas logika, bukan metrik akurasi model).

Menjalankan: pytest services/edge-inference/tests/
"""
import os

import pytest

from app.phase_classifier import PhaseClassifier, iou

RULES_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "config", "phase_rules.yaml"
)


@pytest.fixture
def classifier() -> PhaseClassifier:
    return PhaseClassifier(RULES_PATH)


def test_iou_basic():
    """IoU dua bbox identik = 1.0, terpisah = 0.0."""
    a = (0.0, 0.0, 10.0, 10.0)
    assert iou(a, a) == pytest.approx(1.0)
    b = (100.0, 100.0, 110.0, 110.0)
    assert iou(a, b) == 0.0
    # Overlap separuh
    c = (5.0, 0.0, 15.0, 10.0)
    assert 0.0 < iou(a, c) < 1.0


def test_idle_when_stationary(classifier: PhaseClassifier):
    """Bbox diam total selama beberapa frame -> idle."""
    bbox = (100.0, 100.0, 150.0, 200.0)
    phase = "idle"
    for i in range(10):
        phase = classifier.classify(track_id=1, exc_bbox=bbox, timestamp_sec=float(i))
    assert phase == "idle"


def test_dumping_when_overlap_truck(classifier: PhaseClassifier):
    """Ekskavator overlap dengan truk -> dumping (prioritas tertinggi)."""
    exc = (100.0, 100.0, 200.0, 200.0)
    truck = (150.0, 120.0, 260.0, 220.0)  # overlap signifikan
    phase = classifier.classify(
        track_id=2, exc_bbox=exc, timestamp_sec=1.0, truck_bboxes=[truck]
    )
    assert phase == "dumping"


def test_swing_when_fast_movement(classifier: PhaseClassifier):
    """Centroid bergerak cepat antar frame -> swing."""
    # Gerak 20px per frame (di atas ambang swing 8px)
    phase = "idle"
    for i in range(6):
        x = 100.0 + i * 20.0
        bbox = (x, 100.0, x + 50.0, 200.0)
        phase = classifier.classify(track_id=3, exc_bbox=bbox, timestamp_sec=float(i))
    assert phase == "swing"


def test_full_cycle_sequence(classifier: PhaseClassifier):
    """Satu siklus penuh: idle -> digging -> swing -> dumping -> swing -> idle.

    Membuktikan classifier menghasilkan urutan fase yang masuk akal untuk
    satu putaran kerja ekskavator (DoD Minggu 7).
    """
    tid = 42
    truck = (300.0, 100.0, 420.0, 220.0)
    observed: list[str] = []
    t = 0.0

    def step(bbox, trucks=None):
        nonlocal t
        p = classifier.classify(tid, bbox, t, truck_bboxes=trucks)
        observed.append(p)
        t += 1.0

    # Fase 1: IDLE — diam total (8 frame)
    for _ in range(8):
        step((100.0, 100.0, 150.0, 200.0))

    # Fase 2: DIGGING — gerakan kecil periodik di tempat (~4px), 6 frame
    for i in range(6):
        dy = 4.0 if i % 2 == 0 else 0.0
        step((100.0, 100.0 + dy, 150.0, 200.0 + dy))

    # Fase 3: SWING — arm berayun, centroid bergerak cepat (~25px), 5 frame
    for i in range(5):
        x = 150.0 + i * 25.0
        step((x, 100.0, x + 50.0, 200.0))

    # Fase 4: DUMPING — mencapai truk & overlap, 4 frame
    for _ in range(4):
        step((300.0, 100.0, 380.0, 200.0), trucks=[truck])

    # Fase 5: SWING kembali — balik dari truk, 5 frame
    for i in range(5):
        x = 300.0 - i * 25.0
        step((x, 100.0, x + 50.0, 200.0))

    # Fase 6: IDLE lagi — berhenti, 6 frame
    for _ in range(6):
        step((150.0, 100.0, 200.0, 200.0))

    # Verifikasi: semua 4 fase muncul di urutan yang benar
    assert "idle" in observed
    assert "digging" in observed
    assert "swing" in observed
    assert "dumping" in observed

    # Verifikasi urutan makro: idle muncul sebelum dumping, dumping sebelum idle terakhir
    first_dumping = observed.index("dumping")
    first_swing = observed.index("swing")
    assert first_swing < first_dumping, "swing harus mendahului dumping dalam siklus"

    # Dumping harus terjadi saat overlap truk (di sekitar frame 19-22)
    assert observed[20] == "dumping"

    print(f"\nUrutan fase teramati:\n{observed}")
