"""Eksekusi SQL buatan LLM secara aman terhadap database demo."""
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

DB_PATH = Path(os.environ.get("REPLAY_DB", Path(__file__).parent / "replay.db"))
ALLOWED_TABLES = {"events", "violations", "phases", "cycles", "units"}
ALLOWED_FUNCTIONS = {
    "abs", "avg", "coalesce", "count", "date", "datetime", "group_concat", "ifnull",
    "instr", "json_extract", "julianday", "length", "like", "lower", "max", "min",
    "nullif", "round", "strftime", "substr", "sum", "time", "total", "upper",
}
MAX_ROWS = 50
TIMEOUT_S = 2.0


class QueryRejected(Exception):
    """SQL ditolak oleh guardrail atau gagal dijalankan."""


def connect() -> sqlite3.Connection:
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def _authorize(action: int, arg1: str | None, arg2: str | None, *_: Any) -> int:
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and arg1 in ALLOWED_TABLES:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in ALLOWED_FUNCTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def run_query(sql: str) -> tuple[list[str], list[list[Any]]]:
    """Jalankan satu SELECT. Melempar QueryRejected bila tidak diizinkan."""
    conn = connect()
    deadline = time.monotonic() + TIMEOUT_S
    conn.set_authorizer(_authorize)
    conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
    conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100_000)
    try:
        cursor = conn.execute(sql)  # execute() menolak lebih dari satu statement
        if cursor.description is None:
            raise QueryRejected("Bukan query SELECT")
        columns = [c[0] for c in cursor.description]
        return columns, [list(row) for row in cursor.fetchmany(MAX_ROWS)]
    except (sqlite3.Error, sqlite3.Warning, OverflowError) as exc:
        raise QueryRejected(str(exc)) from exc
    finally:
        conn.close()
