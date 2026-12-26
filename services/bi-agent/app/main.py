"""BI Agent MineTrack AI — natural language → SQL (read-only).

Kontrak endpoint & guardrail: docs/dokumentasi_teknis.md §1 dan §6.
Guardrail WAJIB (CLAUDE.md §4):
  - koneksi SQLite mode=ro (read-only di level koneksi)
  - whitelist tabel: events, violations, phases, cycles, units
  - LIMIT dipaksa pada hasil query (top_k=50)
  - data kosong -> jawab "data tidak tersedia", DILARANG mengekstrapolasi/mengarang

Setup agent (koneksi RO, LLM, executor) diletakkan di `app/agent.py` supaya
dipakai bersama oleh harness evaluasi (eval/run_benchmark.py) tanpa duplikasi.
"""

import asyncio
import concurrent.futures
import os
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.agent import (
    build_agent,
    build_llm,
    build_readonly_db,
    extract_last_sql,
    wrap_question,
)

app = FastAPI(title="MineTrack AI BI Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. Setup DB read-only (whitelist tabel) + LLM Gemini + agent executor.
db = None
try:
    db = build_readonly_db()
except Exception as e:
    print(f"Peringatan: Gagal memuat database saat startup: {e}")

llm = build_llm()

agent_executor = None
if db is not None and llm is not None:
    agent_executor = build_agent(db, llm)

# Batas waktu eksekusi agent (detik). PRD F6 menargetkan < 15 detik; default 30
# memberi ruang untuk multi-step ReAct. Bisa dioverride via env ASK_TIMEOUT_S.
ASK_TIMEOUT_S = float(os.environ.get("ASK_TIMEOUT_S", "30"))


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    sql: str | None = None
    rows_used: int | None = None


@app.get("/health")
def health() -> dict[str, str]:
    status = "ok" if db and llm else "degraded"
    reason = []
    if not db:
        reason.append("db_error")
    if not llm:
        reason.append("missing_gemini_key")
    return {"status": status, "reason": ",".join(reason)}


@app.post("/ask", response_model=AskResponse)
async def ask_agent(req: AskRequest) -> Any:
    """Tanya data operasional via Natural Language.

    JUJUR: tidak ada jawaban hardcoded/fallback berisi angka karangan. Jika agent
    gagal/timeout, kembalikan pesan jujur bahwa jawaban tidak tersedia — sesuai
    guardrail anti-fabrikasi PRD F6.
    """
    if not agent_executor:
        raise HTTPException(status_code=503, detail="BI Agent tidak siap (cek API Key / DB)")

    prompt = wrap_question(req.question)

    try:
        # Eksekusi agent (sinkron) di thread pool agar tidak memblokir event loop.
        loop = asyncio.get_running_loop()
        with concurrent.futures.ThreadPoolExecutor() as pool:
            result = await asyncio.wait_for(
                loop.run_in_executor(pool, lambda: agent_executor.invoke({"input": prompt})),
                timeout=ASK_TIMEOUT_S,
            )

        output_text = result.get("output", "Maaf, saya tidak dapat menjawab pertanyaan ini.")
        # SQL ASLI dari langkah agent (bukan dikarang). None jika tak ada query.
        sql_used = extract_last_sql(result)

        return AskResponse(answer=output_text, sql=sql_used, rows_used=None)

    except TimeoutError:
        # Jujur: waktu habis, BUKAN angka karangan.
        return AskResponse(
            answer=(
                f"Maaf, pemrosesan melebihi batas waktu {ASK_TIMEOUT_S:.0f} detik. "
                "Coba pertanyaan yang lebih spesifik."
            ),
            sql=None,
            rows_used=None,
        )
    except Exception as e:
        print(f"Agent error: {e}")
        return AskResponse(
            answer="Maaf, terjadi kesalahan saat memproses pertanyaan. Data tidak tersedia.",
            sql=None,
            rows_used=None,
        )
