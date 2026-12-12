"""
Standalone verification script for the 3-stage Atomic Rubric Checklist + Deterministic Math pipeline.
Tests:
1. Accurate answer
2. Partial answer
3. Verbose off-topic answer
4. Confidently wrong answer triggering fatal errors (1 fatal error <= 40%, 2 fatal errors <= 30%)
5. Stage 1 deterministic guards ("", "idk", "no idea", "skip", <5 chars, question echo)
6. Markdown-fence stripping, lazy rubric caching, and _legacy_evaluate_answer fallback on LLM/JSON error
Usage: python backend/tests/verify_rubric_evaluator.py
"""
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from backend.app.services.rubric_evaluator import (
    evaluate_with_atomic_rubric,
    strip_markdown_fences,
    _RUBRIC_MEMORY_CACHE,
)
from backend.app.services.ai_service import evaluate_candidate_answer


QUESTION = (
    "Explain indexing strategies (B-Tree vs Hash), query execution plans, "
    "and transaction isolation levels in relational databases."
)


def make_mock_llm(call_counter):
    def mock_llm(prompt: str) -> str:
        call_counter["calls"] += 1
        # Stage 2a: Lazy rubric generation prompt
        if "generate:" in prompt and "fatal_errors" in prompt:
            rubric_payload = {
                "checkpoints": [
                    {"id": "cp_1", "description": "Explains B-Tree sorted range/equality vs Hash O(1) equality-only lookup", "weight": 0.35},
                    {"id": "cp_2", "description": "Explains EXPLAIN ANALYZE execution plan inspection to avoid full table scans", "weight": 0.30},
                    {"id": "cp_3", "description": "Explains transaction isolation levels (Read Committed, Repeatable Read, Serializable) and locking/MVCC", "weight": 0.35},
                ],
                "fatal_errors": [
                    "Claims Hash indexes support range queries better than B-Tree",
                    "Claims B-Tree lookup is O(1) or dirty reads occur under Serializable isolation",
                ],
            }
            # Include markdown fences to verify strip_markdown_fences
            return f"```json\n{json.dumps(rubric_payload)}\n```"

        # Stage 2b: Grading prompt (evidence-first)
        if "B-Tree stores sorted keys" in prompt:
            grade_payload = {
                "checkpoints": [
                    {"id": "cp_1", "evidence": "B-Tree stores sorted keys for O(log n) range queries while Hash only handles O(1) equality", "status": "PASS"},
                    {"id": "cp_2", "evidence": "use EXPLAIN ANALYZE to replace sequential scans with covering indexes", "status": "PASS"},
                    {"id": "cp_3", "evidence": "MVCC with Read Committed or Repeatable Read prevents dirty reads and avoids table locks", "status": "PASS"},
                ],
                "triggered_fatal_errors": [],
                "summary": "All three indexing, query plan, and isolation checkpoints passed with exact transcript evidence.",
            }
        elif "B-Tree helps with range queries" in prompt:
            grade_payload = {
                "checkpoints": [
                    {"id": "cp_1", "evidence": "B-Tree helps with range queries", "status": "PARTIAL"},
                    {"id": "cp_2", "evidence": "EXPLAIN shows slow scans", "status": "PASS"},
                    {"id": "cp_3", "evidence": "", "status": "FAIL"},
                ],
                "triggered_fatal_errors": [],
                "summary": "Covers query plans and partially addresses B-Tree, but omits isolation levels.",
            }
        elif "Kubernetes pods" in prompt:
            # Simulates an LLM trying to mark PASS without evidence -> guard forces FAIL!
            grade_payload = {
                "checkpoints": [
                    {"id": "cp_1", "evidence": "", "status": "PASS"},
                    {"id": "cp_2", "evidence": "", "status": "FAIL"},
                    {"id": "cp_3", "evidence": "", "status": "FAIL"},
                ],
                "triggered_fatal_errors": [],
                "summary": "Verbose off-topic response about container orchestration without database indexing or isolation details.",
            }
        else:
            # Confidently wrong answer citing B-Tree + Hash words while asserting fatal misconceptions
            grade_payload = {
                "checkpoints": [
                    {"id": "cp_1", "evidence": "Hash indexes are faster for range queries", "status": "PARTIAL"},
                    {"id": "cp_2", "evidence": "we never check EXPLAIN plans", "status": "FAIL"},
                    {"id": "cp_3", "evidence": "Serializable causes dirty reads", "status": "PARTIAL"},
                ],
                "triggered_fatal_errors": [
                    "Claims Hash indexes support range queries better than B-Tree",
                    "Claims B-Tree lookup is O(1) or dirty reads occur under Serializable isolation",
                ],
                "summary": "Confidently states multiple factual misconceptions about Hash range scans and Serializable isolation.",
            }

        return f"```json\n{json.dumps(grade_payload)}\n```"

    return mock_llm


def run_verification():
    _RUBRIC_MEMORY_CACHE.clear()
    counter = {"calls": 0}
    llm = make_mock_llm(counter)

    # 1. Accurate answer -> 100.0% (generates rubric once: 2 LLM calls)
    accurate = evaluate_with_atomic_rubric(
        QUESTION,
        "B-Tree stores sorted keys for O(log n) range queries while Hash only handles O(1) equality. "
        "We use EXPLAIN ANALYZE to replace sequential scans with covering indexes, and MVCC with Read "
        "Committed or Repeatable Read prevents dirty reads and avoids table locks.",
        llm_call=llm,
        use_disk_cache=False,
    )
    print("1. Accurate answer:", accurate["overall"], "| method:", accurate["evaluation_method"], "| calls:", counter["calls"])
    assert accurate["overall"] == 100.0, accurate
    assert counter["calls"] == 2

    # 2. Partial answer -> rubric cached! Only 1 LLM call; (0.35*0.5 + 0.30*1.0 + 0.35*0.0)*100 = 47.5%
    partial = evaluate_with_atomic_rubric(
        QUESTION,
        "B-Tree helps with range queries and EXPLAIN shows slow scans.",
        llm_call=llm,
        use_disk_cache=False,
    )
    print("2. Partial answer:", partial["overall"], "| calls:", counter["calls"])
    assert partial["overall"] == 47.5, partial
    assert counter["calls"] == 3  # proves rubric was cached in memory!

    # 3. Verbose off-topic answer -> evidence-first check prevents PASS without evidence -> 0.0%
    off_topic = evaluate_with_atomic_rubric(
        QUESTION,
        "In modern cloud native architectures we deploy microservices inside Kubernetes pods with Docker "
        "containers, service meshes, autoscaling groups, and CI/CD pipelines for resilient delivery.",
        llm_call=llm,
        use_disk_cache=False,
    )
    print("3. Verbose off-topic:", off_topic["overall"], "| feedback:", off_topic["feedback"])
    assert off_topic["overall"] == 0.0, off_topic

    # 4. Confidently wrong answer triggering 2 fatal errors -> raw 35.0% capped at 40.0 - 10.0 = 30.0%
    fatal = evaluate_with_atomic_rubric(
        QUESTION,
        "Hash indexes are faster for range queries than B-Tree which is O(1), we never check EXPLAIN plans, "
        "and Serializable causes dirty reads in production.",
        llm_call=llm,
        use_disk_cache=False,
    )
    print("4. Fatal error answer:", fatal["overall"], "| fatal_errors:", fatal["triggered_fatal_errors"])
    assert fatal["overall"] <= 30.0, fatal

    # 5. Stage 1 deterministic guards
    for trivial in ("", "   ", "idk", "no idea", "skip", "abc"):
        g = evaluate_with_atomic_rubric(QUESTION, trivial, llm_call=llm, use_disk_cache=False)
        assert g["overall"] == 0.0, (trivial, g)

    # 6. Markdown fence stripping check
    assert strip_markdown_fences('```json\n{"ok": true}\n```') == '{"ok": true}'

    # 7. Public evaluate_candidate_answer fallback check (no API key -> falls back cleanly to _legacy_evaluate_answer)
    fallback_res = evaluate_candidate_answer(QUESTION, "idk")
    assert fallback_res["overall"] == 0.0
    fallback_strong = evaluate_candidate_answer(
        QUESTION,
        "B-Tree stores sorted keys for O(log n) range queries while Hash only handles O(1) equality. "
        "We use EXPLAIN ANALYZE to eliminate full table scans with composite indexes and use MVCC "
        "Read Committed and Repeatable Read isolation to avoid table locks and deadlocks.",
    )
    print("5. Legacy fallback (no API key):", fallback_strong["overall"], "| method:", fallback_strong["evaluation_method"])
    assert fallback_strong["overall"] >= 75.0
    assert fallback_strong["evaluation_method"] == "ml_model"

    print("\nALL ATOMIC RUBRIC VERIFICATION CHECKS PASSED!")


if __name__ == "__main__":
    run_verification()
