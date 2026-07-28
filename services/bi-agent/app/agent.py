"""Factory & runner untuk BI Agent — dipakai bersama oleh API (`main.py`) dan
harness evaluasi (`eval/run_benchmark.py`), agar tidak ada duplikasi setup.

Guardrail WAJIB (CLAUDE.md §4):
  - koneksi SQLite mode=ro (read-only di level koneksi URI)
  - whitelist tabel: events, violations, phases, cycles, units
  - LIMIT dipaksa lewat top_k pada agent
  - data kosong -> jawab "data tidak tersedia", DILARANG mengekstrapolasi/mengarang
"""
import os
import pathlib
from typing import Any

from langchain.agents import create_sql_agent
from langchain.agents.agent_types import AgentType
from langchain_community.utilities.sql_database import SQLDatabase
from langchain_google_genai import ChatGoogleGenerativeAI

# Tabel yang boleh diakses agent (whitelist guardrail).
INCLUDE_TABLES = ["events", "violations", "phases", "cycles", "units"]

# Model default. Bisa dioverride via env BI_AGENT_MODEL.
DEFAULT_MODEL = "gemini-1.5-flash"

# Instruksi guardrail yang ditempel ke tiap pertanyaan. Tanpa system prompt kustom,
# create_sql_agent memakai prefix default LangChain; teks ini menambahkan aturan
# anti-fabrikasi & penolakan out-of-scope (PRD F6 AC-2).
GUARDRAIL_PREAMBLE = (
    "Kamu adalah asisten analisis data untuk operasi pertambangan (MineTrack AI). "
    "Jawab HANYA berdasarkan data dari database SQLite yang tersedia. "
    "Jika data tidak ada atau query tidak mengembalikan baris, jawab persis "
    "'data tidak tersedia' — JANGAN mengarang atau mengekstrapolasi angka. "
    "Jika pertanyaan di luar cakupan data operasi tambang (mis. politik, cuaca, "
    "pengetahuan umum), tolak dengan sopan dan katakan pertanyaan itu di luar "
    "cakupan data MineTrack AI. Jawab ringkas dan sertakan angka dari data."
)


def resolve_db_path() -> str:
    """Path DB dari env DB_PATH atau fallback ke data/db/minetrack.db repo."""
    base_dir = pathlib.Path(__file__).parent.parent.parent.parent
    default_db_path = str(base_dir / "data" / "db" / "minetrack.db")
    return os.environ.get("DB_PATH", default_db_path)


def build_readonly_db(db_path: str | None = None) -> SQLDatabase:
    """Bangun SQLDatabase read-only dengan whitelist tabel."""
    path = db_path or resolve_db_path()
    # URI read-only: perubahan/tulis ditolak di level driver SQLite.
    uri_path = f"sqlite:///file:{path}?mode=ro&uri=true"
    return SQLDatabase.from_uri(
        uri_path,
        include_tables=INCLUDE_TABLES,
        sample_rows_in_table_info=3,  # contoh baris untuk konteks format ke LLM
    )


def build_llm(api_key: str | None = None) -> ChatGoogleGenerativeAI | None:
    """Bangun LLM Gemini. Return None jika API key tidak tersedia."""
    key = api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "")
    if not key:
        return None
    model = os.environ.get("BI_AGENT_MODEL", DEFAULT_MODEL)
    return ChatGoogleGenerativeAI(model=model, google_api_key=key, temperature=0.0)


def build_agent(db: SQLDatabase, llm: ChatGoogleGenerativeAI) -> Any:
    """Bangun SQL agent executor (return_intermediate_steps agar SQL asli terlacak)."""
    return create_sql_agent(
        llm=llm,
        db=db,
        agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=False,
        top_k=50,  # guardrail LIMIT baris
        handle_parsing_errors=True,
        agent_executor_kwargs={"return_intermediate_steps": True},
    )


def wrap_question(question: str) -> str:
    """Bungkus pertanyaan user dengan preamble guardrail."""
    return f"{GUARDRAIL_PREAMBLE}\n\nPertanyaan: {question}"


def extract_last_sql(result: dict[str, Any]) -> str | None:
    """Ambil query SQL terakhir yang benar-benar dijalankan agent dari
    intermediate_steps. Return None jika tidak ada (jangan pernah mengarang).
    """
    steps = result.get("intermediate_steps") or []
    last_sql: str | None = None
    for action, _observation in steps:
        tool = getattr(action, "tool", "") or ""
        tool_input = getattr(action, "tool_input", None)
        # Tool eksekusi query di SQLDatabaseToolkit bernama 'sql_db_query'.
        if "query" in tool.lower() and "checker" not in tool.lower():
            if isinstance(tool_input, dict):
                candidate = tool_input.get("query") or tool_input.get("__arg1")
            else:
                candidate = tool_input
            if candidate:
                last_sql = str(candidate).strip()
    return last_sql
