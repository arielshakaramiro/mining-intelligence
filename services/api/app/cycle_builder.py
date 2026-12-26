"""Cycle Builder — agregasi phase events menjadi phases & cycles (Fase 3, F5).

Sumber kebenaran adalah tabel `events` (phase_started/phase_ended). Modul ini
membangun tabel turunan `phases` dan `cycles`. Bisa di-rebuild kapan saja.

PRINSIP KUNCI (Arsitektur.md §4): durasi SELALU dihitung dari timestamp event log,
BUKAN dari posisi frame stream — tahan terhadap lag stream, dapat diaudit.

Formula (dokumentasi_teknis.md §4):
  duration(phase) = ts(phase_ended) − ts(phase_started)
  cycle           = dari digging PERTAMA sampai dumping yang menutup muatan.
                    Excavator loading bersifat MULTI-SCOOP: digging/swing berulang
                    (gali–putar–gali–putar) sebelum satu dumping menuang ke truk.
                    Semua durasi fase di antara diakumulasi. Idle tidak memutus
                    cycle jika gap < IDLE_GAP_MAX (default 20s).
  total_cycle_s   = Σ digging_s + Σ swing_s + Σ dumping_s (dalam satu cycle)
"""

import json
import os
import sqlite3
from datetime import datetime

IDLE_GAP_MAX = float(os.environ.get("IDLE_GAP_MAX", "20"))

# Ambang durasi minimum satu cycle (detik). Cycle di bawah ini dianggap noise
# rule-based (mis. fase digging/dumping yang terlalu pendek untuk siklus alat berat
# nyata) dan tidak dicatat — menjaga kredibilitas angka produktivitas di demo.
MIN_CYCLE_S = float(os.environ.get("MIN_CYCLE_S", "10"))

# Fase inti pembentuk satu siklus. Cycle dimulai dari 'digging' dan ditutup oleh
# 'dumping'. 'swing' opsional di antaranya (kadang tak terdeteksi pada scoop pendek).
CYCLE_START_PHASE = "digging"
CYCLE_END_PHASE = "dumping"
CORE_PHASES = {"digging", "swing", "dumping"}

# Normalisasi prefix unit_id -> unit_type kanonik untuk tabel master `units`.
# Beberapa unit_id memakai prefix pendek (mis. "EXC-115" untuk unit fase ekskavator)
# atau prefix tracker mentah generik ("track-42") yang belum terklasifikasi.
UNIT_TYPE_ALIASES = {
    "exc": "excavator",
    "track": "unclassified",
}


def _parse_ts(ts_str: str) -> datetime:
    return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))


def build_phases(conn: sqlite3.Connection) -> int:
    """Bangun tabel `phases` dari pasangan event phase_started/phase_ended.

    Return jumlah baris phase yang dibuat.
    """
    cur = conn.cursor()
    cur.execute("DELETE FROM phases")

    # Ambil semua event fase, terurut waktu, per unit
    cur.execute("""
        SELECT ts, unit_id, event_type, payload_json
        FROM events
        WHERE event_type IN ('phase_started', 'phase_ended')
        ORDER BY unit_id, ts ASC
    """)
    rows = cur.fetchall()

    # Untuk tiap unit, pasangkan phase_started -> phase_ended berikutnya
    open_phase: dict[str, tuple[str, str]] = {}  # unit_id -> (phase, ts_started)
    count = 0

    for row in rows:
        ts = row["ts"]
        unit_id = row["unit_id"]
        etype = row["event_type"]
        payload = json.loads(row["payload_json"]) if row["payload_json"] else {}
        phase = payload.get("phase", "unknown")

        if etype == "phase_started":
            open_phase[unit_id] = (phase, ts)
        elif etype == "phase_ended":
            if unit_id in open_phase:
                started_phase, ts_started = open_phase.pop(unit_id)
                duration = (_parse_ts(ts) - _parse_ts(ts_started)).total_seconds()
                cur.execute(
                    """
                    INSERT INTO phases (unit_id, phase, ts_started, ts_ended, duration_s)
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (unit_id, started_phase, ts_started, ts, max(0.0, duration)),
                )
                count += 1

    conn.commit()
    return count


def build_cycles(conn: sqlite3.Connection) -> int:
    """Bangun tabel `cycles` dari tabel `phases`.

    Satu cycle = dari fase 'digging' pertama sampai 'dumping' yang menutup muatan
    (model MULTI-SCOOP: digging/swing boleh berulang di antaranya). Fase idle di
    antara boleh selama gap < IDLE_GAP_MAX. Muatan yang tak pernah ditutup dumping
    dibuang (statistik hanya siklus utuh).

    Return jumlah cycle yang dibuat.
    """
    cur = conn.cursor()
    cur.execute("DELETE FROM cycles")

    cur.execute("""
        SELECT unit_id, phase, ts_started, ts_ended, duration_s
        FROM phases
        ORDER BY unit_id, ts_started ASC
    """)
    phases = cur.fetchall()

    # Kelompokkan per unit
    by_unit: dict[str, list] = {}
    for p in phases:
        by_unit.setdefault(p["unit_id"], []).append(p)

    count = 0
    for unit_id, unit_phases in by_unit.items():
        count += _build_cycles_for_unit(cur, unit_id, unit_phases)

    conn.commit()
    return count


def _build_cycles_for_unit(cur: sqlite3.Cursor, unit_id: str, phases: list) -> int:
    """State-machine multi-scoop: dari 'digging' pertama, akumulasi fase inti
    (digging/swing/dumping) & idle-antara, tutup cycle saat 'dumping'.

    Excavator nyata menggali beberapa kali sebelum menuang (digging→swing→digging
    →...→dumping). Jadi urutan tidak dipaksa ketat digging→swing→dumping; cukup
    dimulai 'digging' dan diakhiri 'dumping'. Gap idle > IDLE_GAP_MAX memutus cycle.
    """
    count = 0
    i = 0
    n = len(phases)

    while i < n:
        # Cari awal siklus: fase 'digging'
        if phases[i]["phase"] != CYCLE_START_PHASE:
            i += 1
            continue

        # Rakit satu cycle: akumulasi durasi tiap fase inti sampai ketemu 'dumping'
        durations = {"digging": 0.0, "swing": 0.0, "dumping": 0.0}
        ts_start = phases[i]["ts_started"]
        ts_end = None
        j = i
        last_end_ts = None
        closed = False

        while j < n:
            ph = phases[j]["phase"]

            # Cek gap idle antar fase (dari ts log) — gap besar memutus cycle
            if last_end_ts is not None:
                gap = (_parse_ts(phases[j]["ts_started"]) - _parse_ts(last_end_ts)).total_seconds()
                if gap > IDLE_GAP_MAX:
                    break  # jeda terlalu lama → muatan ini tidak jadi satu cycle

            if ph in CORE_PHASES:
                durations[ph] += phases[j]["duration_s"] or 0.0
                ts_end = phases[j]["ts_ended"]
                last_end_ts = phases[j]["ts_ended"]
                j += 1
                if ph == CYCLE_END_PHASE:
                    closed = True
                    break  # dumping menutup satu cycle (muatan tertuang)
            elif ph == "idle":
                # idle boleh menyela selama tidak melewati IDLE_GAP_MAX (dicek di atas)
                last_end_ts = phases[j]["ts_ended"]
                j += 1
            else:
                break  # fase tak dikenal → hentikan perakitan cycle ini

        if closed and ts_end is not None:
            # Cycle utuh (ditutup dumping). Buang jika terlalu pendek (noise rule-based).
            total = durations["digging"] + durations["swing"] + durations["dumping"]
            if total < MIN_CYCLE_S:
                i = j  # cycle terbentuk tapi di bawah ambang → lewati, jangan catat
                continue
            cur.execute(
                """
                INSERT INTO cycles (unit_id, ts_started, ts_ended,
                    digging_s, swing_s, dumping_s, total_s)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    unit_id,
                    ts_start,
                    ts_end,
                    round(durations["digging"], 1),
                    round(durations["swing"], 1),
                    round(durations["dumping"], 1),
                    round(total, 1),
                ),
            )
            count += 1
            i = j  # lanjut setelah siklus ini
        else:
            i += 1  # muatan tak pernah ditutup dumping → geser 1

    return count


def _normalize_unit_type(raw: str) -> str:
    """Petakan prefix/class_name mentah ke unit_type kanonik (lihat UNIT_TYPE_ALIASES)."""
    return UNIT_TYPE_ALIASES.get(raw.lower(), raw)


def build_units(conn: sqlite3.Connection) -> int:
    """Isi tabel master `units` dari unit_id yang muncul di events.

    `events` adalah source of truth; `units` adalah tabel turunan (seperti phases/cycles).
    unit_type diambil dari payload `class_name` bila ada, jika tidak dari prefix unit_id
    (mis. "excavator-26" -> "excavator"). Idempoten via INSERT OR REPLACE.

    Return jumlah unit unik yang tercatat.
    """
    cur = conn.cursor()
    cur.execute("""
        SELECT unit_id, payload_json
        FROM events
        WHERE unit_id IS NOT NULL
        ORDER BY ts ASC
    """)
    rows = cur.fetchall()

    # unit_id -> unit_type (class_name dari payload lebih diprioritaskan daripada prefix)
    unit_types: dict[str, str] = {}
    for row in rows:
        unit_id = row["unit_id"]
        payload = json.loads(row["payload_json"]) if row["payload_json"] else {}
        class_name = payload.get("class_name")
        if class_name:
            unit_types[unit_id] = _normalize_unit_type(class_name)
        elif unit_id not in unit_types:
            # Fallback: ambil prefix sebelum tanda '-' terakhir ("dump_truck-100" -> "dump_truck")
            prefix = unit_id.rsplit("-", 1)[0] if "-" in unit_id else "unknown"
            unit_types[unit_id] = _normalize_unit_type(prefix)

    cur.execute("DELETE FROM units")
    for unit_id, unit_type in unit_types.items():
        cur.execute(
            "INSERT OR REPLACE INTO units (unit_id, unit_type, label) VALUES (?, ?, ?)",
            (unit_id, unit_type, unit_id),
        )

    conn.commit()
    return len(unit_types)


def rebuild_all(conn: sqlite3.Connection) -> tuple[int, int]:
    """Rebuild units, phases & cycles dari events. Return (n_phases, n_cycles)."""
    build_units(conn)
    n_phases = build_phases(conn)
    n_cycles = build_cycles(conn)
    return n_phases, n_cycles
