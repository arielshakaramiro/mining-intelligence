"""Verifikasi Cycle Builder (DoD Minggu 8).

Mem-feed urutan phase event ke DB in-memory, lalu memastikan:
1. Cycle terbentuk dengan durasi per fase dihitung DARI TIMESTAMP log.
2. Output sesuai contoh DoD: digging 26s, swing 8s, dumping 12s -> total 46s.
3. Fase tak lengkap (digging -> track_lost, tanpa dumping) DIBUANG dari cycles.

Menjalankan: pytest services/api/tests/test_cycle_builder.py -v
"""

import json
import sqlite3
from datetime import UTC, datetime, timedelta

import pytest
from app import cycle_builder


def _make_db() -> sqlite3.Connection:
    """DB in-memory dengan skema minimal yang dibutuhkan."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT, source TEXT, event_type TEXT,
            unit_id TEXT, zone_id TEXT, payload_json TEXT
        );
        CREATE TABLE phases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id TEXT, phase TEXT, ts_started TEXT, ts_ended TEXT, duration_s REAL
        );
        CREATE TABLE cycles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id TEXT, ts_started TEXT, ts_ended TEXT,
            digging_s REAL, swing_s REAL, dumping_s REAL, total_s REAL
        );
        CREATE TABLE units (
            unit_id TEXT PRIMARY KEY, unit_type TEXT, label TEXT
        );
    """)
    return conn


def _emit_phase_events(conn, unit_id, sequence, start=None):
    """sequence = list of (phase, duration_s). Tulis phase_started/phase_ended berpasangan."""
    if start is None:
        start = datetime(2026, 7, 24, 8, 0, 0, tzinfo=UTC)
    t = start
    cur = conn.cursor()
    for phase, dur in sequence:
        # phase_started
        cur.execute(
            "INSERT INTO events (ts, source, event_type, unit_id, payload_json) VALUES (?,?,?,?,?)",
            (t.isoformat(), "edge-01", "phase_started", unit_id, json.dumps({"phase": phase})),
        )
        t = t + timedelta(seconds=dur)
        # phase_ended
        cur.execute(
            "INSERT INTO events (ts, source, event_type, unit_id, payload_json) VALUES (?,?,?,?,?)",
            (t.isoformat(), "edge-01", "phase_ended", unit_id, json.dumps({"phase": phase})),
        )
    conn.commit()
    return t


def test_full_cycle_durations():
    """DoD: digging 26s, swing 8s, dumping 12s -> total 46s."""
    conn = _make_db()
    _emit_phase_events(
        conn,
        "EXC-2",
        [
            ("digging", 26.0),
            ("swing", 8.0),
            ("dumping", 12.0),
        ],
    )

    n_phases, n_cycles = cycle_builder.rebuild_all(conn)
    assert n_phases == 3
    assert n_cycles == 1

    cur = conn.cursor()
    cur.execute("SELECT * FROM cycles WHERE unit_id='EXC-2'")
    cycle = cur.fetchone()
    assert cycle["digging_s"] == pytest.approx(26.0)
    assert cycle["swing_s"] == pytest.approx(8.0)
    assert cycle["dumping_s"] == pytest.approx(12.0)
    assert cycle["total_s"] == pytest.approx(46.0)


def test_incomplete_cycle_dropped():
    """Fase tak lengkap (digging -> swing, TANPA dumping) tidak jadi cycle."""
    conn = _make_db()
    _emit_phase_events(
        conn,
        "EXC-3",
        [
            ("digging", 20.0),
            ("swing", 5.0),
            # tidak ada dumping -> siklus tidak utuh
        ],
    )

    n_phases, n_cycles = cycle_builder.rebuild_all(conn)
    assert n_phases == 2  # phases tetap tercatat
    assert n_cycles == 0  # tapi tidak ada cycle utuh


def test_two_cycles():
    """Dua siklus berturut dari satu unit -> 2 cycle."""
    conn = _make_db()
    _emit_phase_events(
        conn,
        "EXC-4",
        [
            ("digging", 25.0),
            ("swing", 7.0),
            ("dumping", 10.0),
            ("digging", 30.0),
            ("swing", 9.0),
            ("dumping", 11.0),
        ],
    )

    n_phases, n_cycles = cycle_builder.rebuild_all(conn)
    assert n_phases == 6
    assert n_cycles == 2

    cur = conn.cursor()
    cur.execute("SELECT total_s FROM cycles WHERE unit_id='EXC-4' ORDER BY ts_started")
    totals = [r["total_s"] for r in cur.fetchall()]
    assert totals[0] == pytest.approx(42.0)  # 25+7+10
    assert totals[1] == pytest.approx(50.0)  # 30+9+11


def test_multi_scoop_single_cycle():
    """Excavator multi-scoop: digging→swing→digging→swing→dumping = 1 cycle utuh.

    Durasi tiap fase inti diakumulasi; cycle ditutup oleh dumping.
    """
    conn = _make_db()
    _emit_phase_events(
        conn,
        "EXC-7",
        [
            ("digging", 6.0),
            ("swing", 2.0),
            ("digging", 5.0),  # scoop kedua sebelum menuang
            ("swing", 2.0),
            ("dumping", 10.0),
        ],
    )

    n_phases, n_cycles = cycle_builder.rebuild_all(conn)
    assert n_phases == 5
    assert n_cycles == 1

    cur = conn.cursor()
    cur.execute("SELECT * FROM cycles WHERE unit_id='EXC-7'")
    cycle = cur.fetchone()
    assert cycle["digging_s"] == pytest.approx(11.0)  # 6 + 5
    assert cycle["swing_s"] == pytest.approx(4.0)  # 2 + 2
    assert cycle["dumping_s"] == pytest.approx(10.0)
    assert cycle["total_s"] == pytest.approx(25.0)


def test_short_cycle_below_min_dropped():
    """Cycle utuh tapi total < MIN_CYCLE_S (10s) dibuang sebagai noise rule-based."""
    conn = _make_db()
    _emit_phase_events(
        conn,
        "EXC-9",
        [
            ("digging", 2.0),
            ("swing", 0.5),
            ("dumping", 3.0),  # total 5.5s < 10s
        ],
    )

    n_phases, n_cycles = cycle_builder.rebuild_all(conn)
    assert n_phases == 3  # phases tetap tercatat (source apa adanya)
    assert n_cycles == 0  # tapi cycle pendek tidak dicatat


def test_build_units_from_events():
    """units diturunkan dari events: class_name payload > prefix unit_id."""
    conn = _make_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO events (ts, source, event_type, unit_id, payload_json) VALUES (?,?,?,?,?)",
        (
            "2026-07-24T08:00:00+00:00",
            "edge-01",
            "track_started",
            "excavator-26",
            json.dumps({"class_name": "excavator"}),
        ),
    )
    # unit tanpa class_name -> derive dari prefix
    cur.execute(
        "INSERT INTO events (ts, source, event_type, unit_id, payload_json) VALUES (?,?,?,?,?)",
        ("2026-07-24T08:00:01+00:00", "edge-01", "track_started", "dump_truck-100", None),
    )
    # prefix alias: "EXC-115" -> excavator, "track-42" -> unclassified
    cur.execute(
        "INSERT INTO events (ts, source, event_type, unit_id, payload_json) VALUES (?,?,?,?,?)",
        ("2026-07-24T08:00:02+00:00", "edge-01", "phase_started", "EXC-115", None),
    )
    cur.execute(
        "INSERT INTO events (ts, source, event_type, unit_id, payload_json) VALUES (?,?,?,?,?)",
        ("2026-07-24T08:00:03+00:00", "edge-01", "track_started", "track-42", None),
    )
    conn.commit()

    n_units = cycle_builder.build_units(conn)
    assert n_units == 4
    cur.execute("SELECT unit_type FROM units WHERE unit_id='excavator-26'")
    assert cur.fetchone()["unit_type"] == "excavator"
    cur.execute("SELECT unit_type FROM units WHERE unit_id='dump_truck-100'")
    assert cur.fetchone()["unit_type"] == "dump_truck"
    cur.execute("SELECT unit_type FROM units WHERE unit_id='EXC-115'")
    assert cur.fetchone()["unit_type"] == "excavator"
    cur.execute("SELECT unit_type FROM units WHERE unit_id='track-42'")
    assert cur.fetchone()["unit_type"] == "unclassified"


def test_idle_does_not_break_cycle():
    """Idle singkat (< IDLE_GAP_MAX) di tengah siklus tidak memutus cycle."""
    conn = _make_db()
    _emit_phase_events(
        conn,
        "EXC-5",
        [
            ("digging", 20.0),
            ("idle", 3.0),  # jeda singkat
            ("swing", 8.0),
            ("dumping", 12.0),
        ],
    )

    n_phases, n_cycles = cycle_builder.rebuild_all(conn)
    assert n_cycles == 1
    cur = conn.cursor()
    cur.execute("SELECT total_s FROM cycles WHERE unit_id='EXC-5'")
    # total hanya menjumlahkan core (digging+swing+dumping), idle tidak dihitung
    assert cur.fetchone()["total_s"] == pytest.approx(40.0)
