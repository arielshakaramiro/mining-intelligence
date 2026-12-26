"""Factory & runner untuk Hybrid BI Agent (SQL + RAG) — Fase 5 GenAI Multi-Agent.

Guardrail WAJIB (CLAUDE.md §4):
  - koneksi SQLite mode=ro (read-only)
  - data kosong -> jawab "data tidak tersedia", DILARANG mengekstrapolasi/mengarang
  - Hybrid Agent bisa menjawab:
    1) Query SQL (Berapa idle time?) via SQLDatabaseToolkit
    2) Query Aturan (Apa sanksi SOP tidak pakai helm?) via VectorDB Retriever
"""

import os
import pathlib
from typing import Any

from langchain.agents import AgentType, initialize_agent
from langchain.tools import Tool
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_community.chat_models import ChatOllama
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.utilities.sql_database import SQLDatabase
from langchain_community.vectorstores import FAISS
from langchain_google_genai import ChatGoogleGenerativeAI

INCLUDE_TABLES = ["events", "violations", "phases", "cycles", "units"]
# gemini-1.5-flash & 2.5-flash dipensiunkan/ditutup Google untuk user baru (404 per 2026).
# Pakai alias "gemini-flash-latest" agar selalu menunjuk model flash terkini yang tersedia
# — tahan terhadap deprecation berikutnya tanpa perlu ganti kode lagi.
DEFAULT_CLOUD_MODEL = "gemini-flash-latest"
DEFAULT_LOCAL_MODEL = "mistral"

GUARDRAIL_PREAMBLE = (
    "Kamu adalah asisten analisis data dan kebijakan untuk operasi tambang MineTrack AI. "
    "Kamu memiliki DUA jenis alat/tools utama:\n"
    "1. SQL Database: Gunakan alat ini JIKA DAN HANYA JIKA pertanyaan membutuhkan data "
    "kuantitatif, "
    "angka agregasi, atau perhitungan metrik dari database (misal: jumlah pelanggaran, "
    "durasi idle). "
    "Jika alat SQL tidak mengembalikan hasil, jawab 'data tidak tersedia'. JANGAN mengarang "
    "angka.\n"
    "2. SOP/Aturan Retriever: Gunakan alat ini JIKA pertanyaan menanyakan aturan, pedoman, "
    "kebijakan, batasan durasi, atau sanksi operasional perusahaan. "
    "Jika kedua alat tidak memiliki jawaban (contoh: pengetahuan umum di luar tambang), "
    "tolak pertanyaan dengan sopan. "
    "Jawablah dengan ringkas dan profesional."
)


def resolve_db_path() -> str:
    base_dir = pathlib.Path(__file__).parent.parent.parent.parent
    default_db_path = str(base_dir / "data" / "db" / "minetrack.db")
    return os.environ.get("DB_PATH", default_db_path)


def build_readonly_db(db_path: str | None = None) -> SQLDatabase:
    path = db_path or resolve_db_path()
    uri_path = f"sqlite:///file:{path}?mode=ro&uri=true"
    return SQLDatabase.from_uri(
        uri_path,
        include_tables=INCLUDE_TABLES,
        sample_rows_in_table_info=3,
    )


def build_llm(api_key: str | None = None) -> Any:
    use_local = os.environ.get("USE_LOCAL_LLM", "false").lower() in ("true", "1", "yes")

    if use_local:
        model_name = os.environ.get("BI_AGENT_MODEL", DEFAULT_LOCAL_MODEL)
        ollama_base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
        return ChatOllama(model=model_name, base_url=ollama_base_url, temperature=0.0)

    key = api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "")
    if key:
        model_name = os.environ.get("BI_AGENT_MODEL", DEFAULT_CLOUD_MODEL)
        return ChatGoogleGenerativeAI(model=model_name, google_api_key=key, temperature=0.0)

    return None


def build_rag_tool() -> Tool | None:
    """Bangun tool Pencarian Dokumen SOP via FAISS VectorDB lokal."""
    base_dir = pathlib.Path(__file__).parent.parent.parent.parent
    db_dir = base_dir / "data" / "faiss_index"

    if not os.path.exists(db_dir):
        print(
            "Peringatan: VectorDB FAISS tidak ditemukan. Jalankan 'ingest_docs.py' dulu. "
            "Fitur RAG dinonaktifkan."
        )
        return None

    # Offline-first (Arsitektur.md §6): model embedding all-MiniLM-L6-v2 sudah ter-cache
    # lokal saat ingest. Paksa mode offline agar HuggingFace tidak melakukan HEAD request
    # ke huggingface.co tiap load (yang menggantung 10s+retry bila jaringan lambat/terputus).
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

    try:
        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        vectorstore = FAISS.load_local(
            str(db_dir), embeddings, allow_dangerous_deserialization=True
        )
        retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

        def query_sop(query: str) -> str:
            docs = retriever.get_relevant_documents(query)
            if not docs:
                return "Tidak ada dokumen panduan yang sesuai dengan pertanyaan ini."
            return "\n\n".join([d.page_content for d in docs])

        return Tool(
            name="SOP_Retriever",
            func=query_sop,
            description=(
                "Berguna untuk mencari aturan operasional, kebijakan, sanksi, batas waktu, dan "
                "SOP keselamatan perusahaan tambang. Inputkan kata kunci pencariannya."
            ),
        )
    except Exception as e:
        print(f"Gagal memuat RAG Tool: {e}")
        return None


def build_agent(db: SQLDatabase, llm: Any) -> Any:
    """Bangun Hybrid Agent (SQL Toolkit + RAG Tool)."""
    # 1. SQL Toolkit
    sql_toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    tools = sql_toolkit.get_tools()

    # 2. RAG Tool
    rag_tool = build_rag_tool()
    if rag_tool:
        tools.append(rag_tool)

    # 3. Hybrid ReAct Agent
    return initialize_agent(
        tools=tools,
        llm=llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=False,
        max_iterations=10,
        handle_parsing_errors=True,
        return_intermediate_steps=True,
    )


def wrap_question(question: str) -> str:
    return f"{GUARDRAIL_PREAMBLE}\n\nPertanyaan: {question}"


def extract_last_sql(result: dict[str, Any]) -> str | None:
    steps = result.get("intermediate_steps") or []
    last_sql: str | None = None
    for action, _observation in steps:
        tool = getattr(action, "tool", "") or ""
        tool_input = getattr(action, "tool_input", None)
        if "query" in tool.lower() and "checker" not in tool.lower() and "sql" in tool.lower():
            if isinstance(tool_input, dict):
                candidate = tool_input.get("query") or tool_input.get("__arg1")
            else:
                candidate = tool_input
            if candidate:
                last_sql = str(candidate).strip()
    return last_sql
