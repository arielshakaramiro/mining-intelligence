import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))

import ask  # noqa: E402
import main  # noqa: E402
from sql_guard import QueryRejected, run_query  # noqa: E402

client = TestClient(main.app)


def test_select_on_allowed_table_returns_rows() -> None:
    columns, rows = run_query("SELECT COUNT(*) AS n FROM violations")
    assert columns == ["n"] and rows[0][0] > 0


@pytest.mark.parametrize("sql", [
    "DELETE FROM events",
    "DROP TABLE units",
    "SELECT * FROM sqlite_master",
    "SELECT 1; DELETE FROM events",
    "ATTACH DATABASE '/tmp/x.db' AS x",
    "PRAGMA table_info(events)",
    "SELECT zeroblob(100000000)",
    "WITH RECURSIVE r(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM r) SELECT count(*) FROM r",
])
def test_unsafe_sql_is_rejected(sql: str) -> None:
    with pytest.raises(QueryRejected):
        run_query(sql)


def test_rows_are_capped() -> None:
    assert len(run_query("SELECT * FROM events")[1]) == 50


def test_replay_is_marked_simulated_and_sorted() -> None:
    data = client.get("/api/replay").json()
    assert data["simulated"] is True
    stamps = [e["ts"] for e in data["events"]]
    assert stamps == sorted(stamps)
    assert data["cycles"] and data["violations"] and data["units"]


def test_preset_answers_without_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    body = client.post("/api/ask", json={"preset": "violations_by_type"}).json()
    assert body["sql"].startswith("SELECT") and body["rows"]


def test_free_question_without_key_is_503(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert client.post("/api/ask", json={"question": "berapa pelanggaran?"}).status_code == 503


def test_llm_sql_is_executed_and_summarised(monkeypatch: pytest.MonkeyPatch) -> None:
    replies = iter([json.dumps({"sql": "SELECT COUNT(*) FROM cycles"}), "Ada beberapa siklus."])
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(ask, "call_gemini", lambda *a, **k: next(replies))
    body = client.post("/api/ask", json={"question": "berapa siklus?"}).json()
    assert body["answer"] == "Ada beberapa siklus." and body["sql"] == "SELECT COUNT(*) FROM cycles"


def test_llm_bad_sql_returns_no_numbers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    reply = json.dumps({"sql": "DROP TABLE events"})
    monkeypatch.setattr(ask, "call_gemini", lambda *a, **k: reply)
    body = client.post("/api/ask", json={"question": "hapus"}).json()
    assert body["rows"] == [] and body["sql"] is None


def test_overlong_question_is_rejected() -> None:
    assert client.post("/api/ask", json={"question": "a" * 401}).status_code == 422
