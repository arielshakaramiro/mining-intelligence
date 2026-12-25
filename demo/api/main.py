"""API demo replay MineTrack (read-only)."""
import os
import sqlite3
import time
from collections import defaultdict, deque
from typing import Any

import ask
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from sql_guard import connect

app = FastAPI(title="MineTrack Replay API")

# Pembatas sederhana per instance serverless; bukan pengganti kuota di sisi penyedia LLM.
RATE_LIMIT, WINDOW_S = 10, 60
_hits: dict[str, deque[float]] = defaultdict(deque)


class AskRequest(BaseModel):
    question: str | None = Field(default=None, max_length=400)
    preset: str | None = None


def _rows(conn: sqlite3.Connection, sql: str) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute(sql).fetchall()]


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "llm": bool(os.environ.get("GEMINI_API_KEY"))}


@app.get("/api/replay")
def replay() -> dict[str, Any]:
    conn = connect()
    conn.row_factory = sqlite3.Row
    try:
        has_meta = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'meta'").fetchone()
        flag = "SELECT 1 FROM meta WHERE key = 'simulated'"
        simulated = bool(has_meta and conn.execute(flag).fetchone())
        return {
            "simulated": simulated,
            "llm": bool(os.environ.get("GEMINI_API_KEY")),
            "presets": [{"id": k, "label": v[0]} for k, v in ask.PRESETS.items()],
            "units": _rows(conn, "SELECT unit_id, unit_type FROM units ORDER BY unit_id"),
            "events": _rows(conn, "SELECT ts, event_type, unit_id, zone_id,"
                                  " json_extract(payload_json, '$.phase') AS phase"
                                  " FROM events ORDER BY ts"),
            "violations": _rows(conn, "SELECT id, ts, person_track_id, violation_type"
                                      " FROM violations ORDER BY ts"),
            "cycles": _rows(conn, "SELECT id, unit_id, ts_started, ts_ended,"
                                  " digging_s, swing_s, dumping_s, total_s"
                                  " FROM cycles ORDER BY ts_ended"),
        }
    finally:
        conn.close()


@app.post("/api/ask")
def ask_data(body: AskRequest, request: Request) -> dict[str, Any]:
    if body.preset:
        if body.preset not in ask.PRESETS:
            raise HTTPException(404, "Preset tidak dikenal")
        return ask.answer_preset(body.preset)
    question = (body.question or "").strip()
    if not question:
        raise HTTPException(422, "Pertanyaan kosong")
    client = request.headers.get("x-real-ip") or (request.client.host if request.client else "?")
    now, hits = time.monotonic(), _hits[client]
    while hits and now - hits[0] > WINDOW_S:
        hits.popleft()
    if len(hits) >= RATE_LIMIT:
        raise HTTPException(429, "Terlalu banyak pertanyaan, coba lagi sebentar")
    hits.append(now)
    try:
        return ask.answer_question(question)
    except ask.LLMUnavailable as exc:
        detail = "Pertanyaan bebas belum tersedia. Coba pertanyaan contoh."
        raise HTTPException(503, detail) from exc
