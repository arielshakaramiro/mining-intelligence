"""Bangun database demo dari data SIMULASI (bukan hasil deteksi asli).

Skema dan tabel turunan memakai kode API yang sama dengan pipeline asli,
sehingga database rekaman nyata bisa menggantikan file keluaran ini.

Jalankan: python tools/build_replay_db.py
"""
import json
import random
import sqlite3
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "services" / "api"))

from app import cycle_builder, database  # noqa: E402

OUTPUT = ROOT / "demo" / "api" / "replay.db"
START = datetime(2026, 1, 15, 1, 0, tzinfo=UTC)  # 08:00 WIB
SHIFT_S = 30 * 60
LOADING, ROAD = "LOADING_ZONE_01", "HAULING_ROAD_A"


def _ts(seconds: float) -> str:
    return (START + timedelta(seconds=round(seconds, 1))).isoformat().replace("+00:00", "Z")


def build(path: Path = OUTPUT, seed: int = 42) -> None:
    rng = random.Random(seed)
    path.unlink(missing_ok=True)
    database.DB_PATH = str(path)
    database.init_db()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row

    def event(at: float, kind: str, unit: str, zone: str | None = None, **payload: object) -> None:
        conn.execute(
            "INSERT OR IGNORE INTO events (ts, source, event_type, unit_id, zone_id, payload_json)"
            " VALUES (?, 'sim-01', ?, ?, ?, ?)",
            (_ts(at), kind, unit, zone, json.dumps(payload) if payload else None),
        )

    # Ekskavator: beberapa scoop (gali, putar) lalu satu kali tuang, diselingi idle.
    for index, unit in enumerate(("excavator-1", "excavator-2")):
        t = 5.0 + index * 20
        event(t, "track_started", unit, class_name="excavator")
        event(t + 1, "zone_entered", unit, LOADING)
        while t < SHIFT_S - 120:
            steps: list[tuple[str, float]] = []
            for _ in range(rng.randint(1, 3)):
                steps += [("digging", rng.uniform(9, 18)), ("swing", rng.uniform(4, 9))]
            slow = 2.2 if rng.random() < 0.08 else 1.0  # sesekali siklus lambat (anomali)
            steps += [("dumping", rng.uniform(6, 11) * slow), ("idle", rng.uniform(8, 45))]
            for phase, duration in steps:
                event(t, "phase_started", unit, phase=phase)
                t += duration
                event(t, "phase_ended", unit, phase=phase)
                t += 0.1
        event(SHIFT_S - 10, "track_lost", unit)

    # Dump truck: bolak-balik antara area loading dan jalan angkut.
    for index in range(1, 5):
        unit = f"dump_truck-{index}"
        t = index * 55.0
        while t < SHIFT_S - 200:
            load, haul = rng.uniform(70, 150), rng.uniform(40, 90)
            event(t, "track_started", unit, class_name="dump_truck")
            event(t + 1, "zone_entered", unit, LOADING)
            event(t + load, "zone_exited", unit, LOADING)
            event(t + load + 1, "zone_entered", unit, ROAD)
            event(t + load + haul, "zone_exited", unit, ROAD)
            event(t + load + haul + 1, "track_lost", unit)
            t += load + haul + rng.uniform(60, 220)

    # Pekerja dan pelanggaran APD (tanpa foto bukti karena data simulasi).
    for index in range(1, 7):
        unit = f"person-{index}"
        event(rng.uniform(10, 300), "track_started", unit, class_name="person")
    for _ in range(14):
        at = rng.uniform(320, SHIFT_S - 30)
        person = f"person-{rng.randint(1, 6)}"
        kind = rng.choice(("no_helmet", "no_helmet", "no_vest"))
        event(at, "ppe_violation", person, violation_type=kind, person_track_id=person)
        conn.execute(
            "INSERT INTO violations (ts, person_track_id, violation_type, snapshot_path, camera_id)"
            " VALUES (?, ?, ?, '', 'sim-01')",
            (_ts(at), person, kind),
        )

    conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    conn.execute("INSERT INTO meta VALUES ('simulated', '1')")
    conn.commit()
    cycle_builder.rebuild_all(conn)
    conn.execute("PRAGMA journal_mode=DELETE")  # file tunggal, aman di filesystem read-only
    conn.commit()
    conn.close()


if __name__ == "__main__":
    build()
    print(f"Data simulasi ditulis ke {OUTPUT}")
