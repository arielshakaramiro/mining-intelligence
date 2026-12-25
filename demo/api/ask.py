"""Tanya-data: pertanyaan -> SQL read-only -> jawaban berdasarkan hasil query."""
import json
import os
from pathlib import Path
from typing import Any

import httpx
from sql_guard import QueryRejected, run_query

MODEL = os.environ.get("BI_AGENT_MODEL", "gemini-flash-latest")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
NVIDIA_MODEL = os.environ.get("NVIDIA_MODEL", "deepseek-ai/deepseek-v4.1-flash")
SOP = (Path(__file__).parent / "sop.txt").read_text(encoding="utf-8")

SCHEMA = """
units(unit_id, unit_type: excavator|dump_truck|person, label)
events(id, ts ISO-8601 UTC, source, event_type, unit_id, zone_id, payload_json)
  event_type: track_started|track_lost|zone_entered|zone_exited
              |phase_started|phase_ended|ppe_violation
  zone_id: LOADING_ZONE_01|HAULING_ROAD_A
violations(id, ts, person_track_id, violation_type: no_helmet|no_vest, camera_id)
phases(id, unit_id, phase: digging|swing|dumping|idle, ts_started, ts_ended, duration_s)
cycles(id, unit_id, ts_started, ts_ended, digging_s, swing_s, dumping_s, total_s)
"""

PRESETS: dict[str, tuple[str, str]] = {
    "violations_by_type": (
        "Pelanggaran APD per jenis",
        "SELECT violation_type, COUNT(*) AS total FROM violations"
        " GROUP BY violation_type ORDER BY total DESC",
    ),
    "cycle_by_unit": (
        "Rata-rata siklus per ekskavator",
        "SELECT unit_id, COUNT(*) AS cycles, ROUND(AVG(total_s), 1) AS avg_s"
        " FROM cycles GROUP BY unit_id",
    ),
    "slowest_cycles": (
        "Lima siklus paling lambat",
        "SELECT unit_id, ts_started, total_s FROM cycles ORDER BY total_s DESC LIMIT 5",
    ),
}

PLAN_PROMPT = f"""You translate questions about a mine operation into one SQLite SELECT.
Schema:{SCHEMA}
Company safety SOP:
{SOP}
Reply with JSON only: {{"sql": "<query>"}} when numbers from the database are needed,
or {{"sql": null, "answer": "<answer>"}} when the SOP alone answers it
or the question is out of scope.
Never invent numbers. No recursive queries. Answer in the language of the question."""

ANSWER_PROMPT = f"""Answer the question in the language it was asked, in at most three sentences,
using only the query result and this SOP. If the result is empty, say the data is not available.
SOP:
{SOP}"""


class LLMUnavailable(Exception):
    """API key tidak ada atau layanan LLM gagal."""


def call_gemini(system: str, user: str, as_json: bool = False) -> str:
    key = os.environ.get("GEMINI_API_KEY", "")
    body: dict[str, Any] = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": 0},
    }
    if as_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    try:
        response = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
            headers={"x-goog-api-key": key},
            json=body,
            timeout=20,
        )
        response.raise_for_status()
        parts = response.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip()
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise LLMUnavailable(str(exc)) from exc


def _call_openai_style(
    url: str, key: str, model: str, system: str, user: str, extra: dict[str, Any]
) -> str:
    body: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0,
        **extra,
    }
    try:
        response = httpx.post(
            url, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=20
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError, ValueError, AttributeError) as exc:
        raise LLMUnavailable(str(exc)) from exc


def call_groq(system: str, user: str, as_json: bool = False) -> str:
    extra: dict[str, Any] = {"response_format": {"type": "json_object"}} if as_json else {}
    return _call_openai_style(
        "https://api.groq.com/openai/v1/chat/completions",
        os.environ.get("GROQ_API_KEY", ""), GROQ_MODEL, system, user, extra,
    )


def call_nvidia(system: str, user: str, as_json: bool = False) -> str:
    # JSON mode tidak dipakai: prompt sudah meminta JSON dan pagar ``` dibuang saat parsing.
    return _call_openai_style(
        "https://integrate.api.nvidia.com/v1/chat/completions",
        os.environ.get("NVIDIA_API_KEY", ""), NVIDIA_MODEL, system, user, {},
    )


def llm_available() -> bool:
    keys = ("GROQ_API_KEY", "GEMINI_API_KEY", "NVIDIA_API_KEY")
    return any(os.environ.get(k) for k in keys)


def call_llm(system: str, user: str, as_json: bool = False) -> str:
    """Urutan: Groq, Gemini, NVIDIA (DeepSeek); hanya yang punya key yang dicoba."""
    last = LLMUnavailable("Belum ada API key LLM yang dipasang")
    providers = (
        ("GROQ_API_KEY", call_groq),
        ("GEMINI_API_KEY", call_gemini),
        ("NVIDIA_API_KEY", call_nvidia),
    )
    for env, call in providers:
        if os.environ.get(env):
            try:
                return call(system, user, as_json=as_json)
            except LLMUnavailable as exc:
                last = exc
    raise last


def _result(answer: str | None, sql: str | None = None, columns: list[str] | None = None,
            rows: list[list[Any]] | None = None) -> dict[str, Any]:
    return {"answer": answer, "sql": sql, "columns": columns or [], "rows": rows or []}


def answer_preset(preset: str) -> dict[str, Any]:
    _, sql = PRESETS[preset]
    columns, rows = run_query(sql)
    return _result(None, sql, columns, rows)


def answer_question(question: str) -> dict[str, Any]:
    try:
        reply = call_llm(PLAN_PROMPT, question, as_json=True)
        plan = json.loads(reply.removeprefix("```json").strip("`").strip())
        sql = plan.get("sql")
        if not sql:
            return _result(str(plan.get("answer") or "Data tidak tersedia."))
        columns, rows = run_query(str(sql))
    except (json.JSONDecodeError, AttributeError, QueryRejected):
        return _result("Pertanyaan ini tidak bisa dijawab dengan aman dari data yang ada.")
    evidence = json.dumps({"question": question, "columns": columns, "rows": rows})
    return _result(call_llm(ANSWER_PROMPT, evidence), sql, columns, rows)
