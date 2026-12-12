import hashlib
import json
import os
import re
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from ..ml.features import extract_evaluation_features
from ..ml.rubrics import match_rubric

STATUS_VALUES: Dict[str, float] = {
    "PASS": 1.0,
    "PARTIAL": 0.5,
    "FAIL": 0.0,
}

TRIVIAL_RESPONSES = {
    "",
    "idk",
    "i dont know",
    "i don't know",
    "dont know",
    "don't know",
    "no idea",
    "skip",
    "pass",
    "none",
    "na",
    "n/a",
    "nothing",
    "not sure",
    "no answer",
    "no response",
    "no answer provided",
    "no response provided",
    "no response recorded",
    "# no code submitted",
    "write your solution below",
}

_CACHE_PATH = Path(__file__).resolve().parent / "_rubric_cache.json"
_RUBRIC_MEMORY_CACHE: Dict[str, Dict[str, Any]] = {}


def strip_markdown_fences(raw_text: str) -> str:
    """Safely strips ```json ... ``` or ``` ... ``` markdown fences before json.loads."""
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json|JSON)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


def parse_json_response(raw_text: str) -> Dict[str, Any]:
    cleaned = strip_markdown_fences(raw_text)
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object from LLM response.")
    return data


def call_gemini_json(prompt: str, temperature: float = 0.0, timeout: int = 8) -> Dict[str, Any]:
    """
    Calls the existing Gemini REST client at temperature=0 and returns parsed JSON.
    Raises RuntimeError if no API key is configured.
    """
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not gemini_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
    req_data = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "response_mime_type": "application/json",
        },
    }).encode("utf-8")

    req = urllib.request.Request(url, data=req_data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        res_body = json.loads(response.read().decode("utf-8"))
        text_content = res_body["candidates"][0]["content"]["parts"][0]["text"]
        return parse_json_response(text_content)


def _question_cache_key(question_text: str) -> str:
    normalized = re.sub(r"\s+", " ", (question_text or "").strip().lower())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def _load_disk_cache() -> Dict[str, Dict[str, Any]]:
    if not _CACHE_PATH.is_file():
        return {}
    try:
        data = json.loads(_CACHE_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_disk_cache(cache: Dict[str, Dict[str, Any]]) -> None:
    try:
        _CACHE_PATH.write_text(json.dumps(cache, indent=2), encoding="utf-8")
    except Exception:
        # Caching failure must never fail interview evaluation.
        pass


def _normalize_rubric(raw_rubric: Dict[str, Any]) -> Dict[str, Any]:
    raw_cps = raw_rubric.get("checkpoints") or []
    checkpoints: List[Dict[str, Any]] = []

    for idx, cp in enumerate(raw_cps[:4], start=1):
        if not isinstance(cp, dict):
            continue
        desc = str(cp.get("description") or "").strip()
        if not desc:
            continue
        cp_id = str(cp.get("id") or f"cp_{idx}").strip()
        try:
            weight = max(0.05, float(cp.get("weight", 1.0)))
        except (TypeError, ValueError):
            weight = 1.0
        checkpoints.append({"id": cp_id, "description": desc, "weight": weight})

    if not checkpoints:
        raise ValueError("Generated rubric contained no valid checkpoints.")

    total_weight = sum(cp["weight"] for cp in checkpoints)
    for cp in checkpoints:
        cp["weight"] = round(cp["weight"] / total_weight, 4)
    # Adjust rounding drift on the final checkpoint so weights sum strictly to 1.0
    if len(checkpoints) > 0:
        drift = round(1.0 - sum(cp["weight"] for cp in checkpoints), 4)
        checkpoints[-1]["weight"] = round(checkpoints[-1]["weight"] + drift, 4)

    fatal_errors = [
        str(fe).strip()
        for fe in (raw_rubric.get("fatal_errors") or [])[:3]
        if str(fe).strip()
    ]

    return {
        "checkpoints": checkpoints,
        "fatal_errors": fatal_errors,
    }


def check_deterministic_guards(
    question_text: str,
    answer_text: str,
    starter_code: str = "",
) -> Optional[Dict[str, Any]]:
    """
    Stage 1: Immediately returns 0.0 for empty, trivial, <5-char, echoed, or stub responses.
    """
    raw_text = (answer_text or "").strip()
    normalized = re.sub(r"[^a-zA-Z0-9#'\s/-]", "", raw_text.lower()).strip()

    if len(raw_text) < 5 or normalized in TRIVIAL_RESPONSES:
        return {
            "relevance": 0.0,
            "correctness": 0.0,
            "completeness": 0.0,
            "skill_alignment": 0.0,
            "overall": 0.0,
            "feedback": "No substantive answer was provided for this question. All scoring dimensions are 0%.",
            "evaluation_method": "non_answer_guard",
            "quality_tier": "invalid_echo_or_empty",
            "relevance_confidence": 100.0,
        }

    _, diag_meta = extract_evaluation_features(question_text, raw_text, starter_code)

    if diag_meta["is_question_echo"]:
        return {
            "relevance": 0.0,
            "correctness": 0.0,
            "completeness": 0.0,
            "skill_alignment": 0.0,
            "overall": 0.0,
            "feedback": "No original answer was provided: the response repeated or paraphrased the question prompt.",
            "evaluation_method": "non_answer_guard",
            "quality_tier": "invalid_echo_or_empty",
            "relevance_confidence": 100.0,
        }

    if diag_meta["code_is_stub"]:
        return {
            "relevance": 0.0,
            "correctness": 0.0,
            "completeness": 0.0,
            "skill_alignment": 0.0,
            "overall": 0.0,
            "feedback": "Submitted code contains only starter template signatures or 'pass' placeholders without implementation.",
            "evaluation_method": "non_answer_guard",
            "quality_tier": "invalid_echo_or_empty",
            "relevance_confidence": 100.0,
        }

    if diag_meta["is_audio_check_or_filler"]:
        return {
            "relevance": 0.0,
            "correctness": 0.0,
            "completeness": 0.0,
            "skill_alignment": 0.0,
            "overall": 0.0,
            "feedback": "Response contained microphone check phrases or filler words without a technical answer.",
            "evaluation_method": "non_answer_guard",
            "quality_tier": "invalid_echo_or_empty",
            "relevance_confidence": 100.0,
        }

    return None


def get_or_generate_rubric(
    question_text: str,
    reference_answer: str = "",
    llm_call: Callable[[str], Any] = call_gemini_json,
    use_disk_cache: bool = True,
) -> Dict[str, Any]:
    """
    Stage 2a: Lazily generates 3-4 weighted checkpoints (weights summing to 1.0)
    and 1-3 fatal_errors for a question, caching in memory and JSON.
    """
    cache_key = _question_cache_key(question_text)
    if cache_key in _RUBRIC_MEMORY_CACHE:
        return _RUBRIC_MEMORY_CACHE[cache_key]

    if use_disk_cache:
        disk_cache = _load_disk_cache()
        if cache_key in disk_cache:
            normalized = _normalize_rubric(disk_cache[cache_key])
            _RUBRIC_MEMORY_CACHE[cache_key] = normalized
            return normalized

    ref = (reference_answer or "").strip() or match_rubric(question_text)["reference_answer"]

    prompt = f"""You are a senior technical interviewer designing an atomic grading rubric.
Given the interview question and reference answer below, generate:
1. 3 to 4 distinct, verifiable atomic checkpoints ("checkpoints"), each with:
   - "id": short identifier like "cp_1", "cp_2", ...
   - "description": a concrete technical concept, mechanism, or edge case required in a strong answer
   - "weight": positive float such that all checkpoint weights sum to 1.0
2. 1 to 3 severe factual misconceptions or anti-patterns ("fatal_errors") that would prove a candidate does not understand the core topic if stated.

Question: {question_text}
Reference Answer: {ref}

Return strictly valid JSON only:
{{
  "checkpoints": [
    {{"id": "cp_1", "description": "...", "weight": 0.35}}
  ],
  "fatal_errors": ["..."]
}}"""

    raw_response = llm_call(prompt)
    parsed = parse_json_response(raw_response) if isinstance(raw_response, str) else raw_response
    normalized = _normalize_rubric(parsed)

    _RUBRIC_MEMORY_CACHE[cache_key] = normalized
    if use_disk_cache:
        disk_cache = _load_disk_cache()
        disk_cache[cache_key] = normalized
        _save_disk_cache(disk_cache)

    return normalized


def grade_with_evidence(
    question_text: str,
    answer_text: str,
    rubric: Dict[str, Any],
    llm_call: Callable[[str], Any] = call_gemini_json,
) -> Dict[str, Any]:
    """
    Stage 2b: Evidence-first LLM grading at temperature=0.
    Weights and final math are intentionally excluded from the prompt.
    """
    checkpoints_for_prompt = [
        {"id": cp["id"], "description": cp["description"]}
        for cp in rubric["checkpoints"]
    ]
    fatal_errors = rubric.get("fatal_errors") or []

    prompt = f"""You are a strict technical evaluator. Evaluate the candidate's response against each checkpoint below.
For EVERY checkpoint:
1. First extract an exact verbatim quote ("evidence") from the candidate's transcript supporting that checkpoint (or "" if absent).
2. Only AFTER extracting evidence, assign "status": "PASS", "PARTIAL", or "FAIL". If no valid evidence exists in the transcript, status MUST be "FAIL".
3. Check if the candidate explicitly stated any of the listed fatal errors; list only clearly triggered ones in "triggered_fatal_errors".

Question: {question_text}
Checkpoints: {json.dumps(checkpoints_for_prompt)}
Fatal Errors to Watch For: {json.dumps(fatal_errors)}
Candidate Transcript: {answer_text}

Return strictly valid JSON only:
{{
  "checkpoints": [
    {{"id": "cp_1", "evidence": "...", "status": "PASS"}}
  ],
  "triggered_fatal_errors": [],
  "summary": "Concise 1-2 sentence technical assessment."
}}"""

    raw_response = llm_call(prompt)
    parsed = parse_json_response(raw_response) if isinstance(raw_response, str) else raw_response

    by_id: Dict[str, Dict[str, str]] = {}
    for item in parsed.get("checkpoints") or []:
        if not isinstance(item, dict):
            continue
        cp_id = str(item.get("id") or "").strip()
        evidence = str(item.get("evidence") or "").strip()
        status = str(item.get("status") or "FAIL").strip().upper()
        if status not in STATUS_VALUES:
            status = "FAIL"
        # Enforce evidence-first invariant: cannot pass/partial without transcript evidence
        if status in ("PASS", "PARTIAL") and not evidence:
            status = "FAIL"
        by_id[cp_id] = {"id": cp_id, "evidence": evidence, "status": status}

    normalized_results = []
    for cp in rubric["checkpoints"]:
        entry = by_id.get(cp["id"], {"id": cp["id"], "evidence": "", "status": "FAIL"})
        normalized_results.append(entry)

    triggered = [
        str(fe).strip()
        for fe in (parsed.get("triggered_fatal_errors") or [])
        if str(fe).strip()
    ]

    return {
        "checkpoints": normalized_results,
        "triggered_fatal_errors": triggered,
        "summary": str(parsed.get("summary") or "").strip(),
    }


def compute_deterministic_score(
    rubric: Dict[str, Any],
    grade_result: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Stage 3: Deterministic score calculation in Python code.
    """
    status_by_id = {c["id"]: c["status"] for c in grade_result.get("checkpoints") or []}

    weighted_sum = 0.0
    passed_count = 0
    partial_count = 0
    total_cps = len(rubric["checkpoints"])

    for cp in rubric["checkpoints"]:
        status = status_by_id.get(cp["id"], "FAIL")
        val = STATUS_VALUES.get(status, 0.0)
        weighted_sum += cp["weight"] * val
        if status == "PASS":
            passed_count += 1
        elif status == "PARTIAL":
            partial_count += 1

    score = 100.0 * weighted_sum
    triggered_fatal = grade_result.get("triggered_fatal_errors") or []

    if triggered_fatal:
        score = min(score, 40.0)
        if len(triggered_fatal) > 1:
            score -= 10.0 * (len(triggered_fatal) - 1)

    score = round(max(0.0, min(100.0, score)), 1)

    # Derive sub-dimensions deterministically for downstream scorecards while keeping
    # overall strictly equal to Stage 3 math.
    completeness = round(
        max(0.0, min(100.0, (passed_count + 0.5 * partial_count) / max(total_cps, 1) * 100.0)),
        1,
    )
    if triggered_fatal:
        correctness = round(min(score, 35.0), 1)
        relevance = round(min(max(score, 20.0), 60.0), 1)
        skill_alignment = round(min(score, 40.0), 1)
    else:
        correctness = score
        relevance = round(min(100.0, score + (5.0 if score > 0 else 0.0)), 1)
        skill_alignment = score

    if triggered_fatal:
        quality_tier = "wrong_or_offtopic"
    elif score >= 75.0:
        quality_tier = "strong"
    elif score >= 40.0:
        quality_tier = "partial"
    else:
        quality_tier = "wrong_or_offtopic"

    summary = grade_result.get("summary") or ""
    if triggered_fatal and not summary:
        summary = f"Confident misconception detected ({triggered_fatal[0]}). Score capped due to fatal technical error."
    elif not summary:
        summary = f"Atomic rubric check: {passed_count}/{total_cps} checkpoints passed, {partial_count} partial."

    return {
        "relevance": relevance,
        "correctness": correctness,
        "completeness": completeness,
        "skill_alignment": skill_alignment,
        "overall": score,
        "feedback": summary[:500],
        "evaluation_method": "atomic_rubric",
        "quality_tier": quality_tier,
        "relevance_confidence": 95.0 if not triggered_fatal else 90.0,
        "rubric_checkpoints": grade_result.get("checkpoints") or [],
        "triggered_fatal_errors": triggered_fatal,
    }


def evaluate_with_atomic_rubric(
    question_text: str,
    answer_text: str,
    starter_code: str = "",
    reference_answer: str = "",
    llm_call: Callable[[str], Any] = call_gemini_json,
    predefined_rubric: Optional[Dict[str, Any]] = None,
    use_disk_cache: bool = True,
) -> Dict[str, Any]:
    """
    Runs the full 3-stage Atomic Rubric Checklist + Deterministic Math pipeline.
    Raises on LLM/JSON error so caller can fall back to _legacy_evaluate_answer.
    """
    # Stage 1: Deterministic Guards
    guard_result = check_deterministic_guards(question_text, answer_text, starter_code)
    if guard_result is not None:
        return guard_result

    # Stage 2: Lazy Atomic Rubric + Evidence-First LLM Check
    rubric = (
        _normalize_rubric(predefined_rubric)
        if predefined_rubric is not None
        else get_or_generate_rubric(
            question_text,
            reference_answer=reference_answer,
            llm_call=llm_call,
            use_disk_cache=use_disk_cache,
        )
    )
    grade_result = grade_with_evidence(
        question_text,
        answer_text,
        rubric,
        llm_call=llm_call,
    )

    # Stage 3: Deterministic Score Math
    return compute_deterministic_score(rubric, grade_result)
