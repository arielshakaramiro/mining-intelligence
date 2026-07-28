"""Harness Evaluasi Hybrid BI Agent (Fase 5) - Menguji SQL + RAG
Script ini memvalidasi apakah LangChain agent sanggup mengambil dokumen RAG.
"""
import os
import sys
import yaml
import pathlib

_HERE = pathlib.Path(__file__).parent
_BI_ROOT = _HERE.parent
_REPO = _BI_ROOT.parent.parent
if str(_BI_ROOT) not in sys.path:
    sys.path.insert(0, str(_BI_ROOT))

from app.agent import build_agent, build_llm, build_readonly_db, wrap_question

def main():
    print("=== Menjalankan Evaluasi Hybrid Agent (SQL + RAG) ===")
    # Wajib ada Gemini API Key untuk run test yang terpercaya tanpa harus nunggu Ollama lokal
    if not os.environ.get("GEMINI_API_KEY"):
         print("Silakan jalankan script ini dengan GEMINI_API_KEY=xxx di environment Anda.")
         sys.exit(1)
         
    llm = build_llm()
    db = build_readonly_db()
    agent = build_agent(db, llm)

    benchmark_path = os.path.join(_BI_ROOT, "tests", "benchmark_rag.yaml")
    with open(benchmark_path) as f:
        questions = yaml.safe_load(f).get("questions", [])

    correct = 0
    total = len(questions)

    for q in questions:
        print(f"\n[Q] {q['question']}")
        result = agent.invoke({"input": wrap_question(q["question"])})
        ans = result.get("output", "")
        print(f"[A] {ans}")
        
        if str(q["expected_value"]).lower() in ans.lower():
            correct += 1
            print(" -> CORRECT (sesuai SOP)")
        else:
            print(f" -> FAIL (Expected: {q['expected_value']})")

    print(f"\n--- HASIL: {correct}/{total} Benar ---")

if __name__ == "__main__":
    main()
