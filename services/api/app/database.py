"""Konfigurasi SQLite Database untuk API Tier 2.

Menggunakan sqlite3 bawaan Python karena ini MVP, namun telah
dioptimalkan (WAL Mode) untuk mendukung konkurensi (multi-writer)
tanpa mengorbankan portabilitas "Zero-Config" Edge Server.
Sesuai dengan prinsip "Boring technology wins" di docs/maintenance.md.
"""

import os

# DB_PATH dari environment variable atau fallback ke default local dev
# Gunakan relative path local jika berjalan di luar docker (bukan /app/...)
import pathlib
import sqlite3
from collections.abc import Generator

default_db_path = str(
    pathlib.Path(__file__).parent.parent.parent.parent / "data" / "db" / "minetrack.db"
)
DB_PATH = os.environ.get("DB_PATH", default_db_path)


def _enable_wal_mode(conn: sqlite3.Connection) -> None:
    """Mengaktifkan optimasi performa SQLite untuk produksi (Edge Server).

    WAL (Write-Ahead Logging) memungkinkan proses baca dan tulis terjadi
    secara bersamaan (High Concurrency). SYNCHRONOUS=NORMAL mengurangi
    overhead disk I/O, menjaga performa tetap kencang.
    """
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA synchronous=NORMAL;")
    cursor.execute("PRAGMA cache_size=-64000;")  # 64MB cache
    cursor.execute("PRAGMA temp_store=MEMORY;")
    cursor.close()


def get_db() -> Generator[sqlite3.Connection, None, None]:
    """Dependency generator untuk koneksi DB per request."""
    # timeout=10 agar tidak langsung "database is locked" saat antrean tulis
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10.0)
    conn.row_factory = sqlite3.Row  # Agar bisa diakses seperti dict (row['id'])

    # Pastikan setiap koneksi memanfaatkan pragma yang tepat
    _enable_wal_mode(conn)

    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Buat tabel jika belum ada (sesuai docs/dokumentasi_teknis.md §3)."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    _enable_wal_mode(conn)
    cursor = conn.cursor()

    # Tabel Inti (events)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        source TEXT NOT NULL,
        event_type TEXT NOT NULL,
        unit_id TEXT,
        zone_id TEXT,
        payload_json TEXT,
        UNIQUE(source, ts, event_type, unit_id)
    )
    """)

    # Tabel Metadata Unit
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS units (
        unit_id TEXT PRIMARY KEY,
        unit_type TEXT NOT NULL,
        label TEXT
    )
    """)

    # --- Tabel agregasi (untuk Phase 2, 3, dst tapi kita inisiasi sekarang) ---
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS violations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        person_track_id TEXT NOT NULL,
        violation_type TEXT NOT NULL,
        snapshot_path TEXT NOT NULL,
        camera_id TEXT DEFAULT 'edge-01'
    )
    """)

    # Index untuk pencarian lebih cepat di endpoint /violations
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_violations_ts ON violations(ts)")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS phases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        unit_id TEXT NOT NULL,
        phase TEXT NOT NULL,
        ts_started TEXT NOT NULL,
        ts_ended TEXT,
        duration_s REAL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cycles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        unit_id TEXT NOT NULL,
        ts_started TEXT NOT NULL,
        ts_ended TEXT NOT NULL,
        digging_s REAL,
        swing_s REAL,
        dumping_s REAL,
        total_s REAL NOT NULL
    )
    """)

    conn.commit()
    conn.close()
    print(f"Database initialized at {DB_PATH} with WAL optimization")


if __name__ == "__main__":
    init_db()
