import ast
import math
import re
from difflib import SequenceMatcher
from typing import Dict, Any, List, Tuple, Set

from .rubrics import match_rubric

STOP_WORDS: Set[str] = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can", "could",
    "did", "do", "does", "doing", "done", "each", "else", "few", "for", "from", "get",
    "got", "had", "has", "have", "having", "he", "her", "here", "hers", "him", "his",
    "how", "i", "if", "in", "into", "is", "it", "its", "just", "let", "many", "may",
    "me", "more", "most", "much", "my", "no", "nor", "not", "now", "of", "off", "on",
    "once", "only", "or", "other", "our", "out", "over", "own", "please", "same", "see",
    "she", "should", "so", "some", "such", "than", "that", "the", "their", "them",
    "then", "there", "these", "they", "this", "those", "through", "to", "too", "under",
    "up", "us", "very", "was", "we", "were", "what", "when", "where", "which", "while",
    "who", "whom", "why", "will", "with", "would", "you", "your", "discuss", "explain",
    "describe", "compare", "walk", "write", "implement", "tell", "design", "developed",
    "projects", "supporting", "systems", "capacity", "mechanisms", "strategies"
}

FILLER_WORDS: Set[str] = {
    "hello", "hi", "hey", "audible", "testing", "test", "mic", "microphone", "check",
    "ok", "okay", "yeah", "yes", "no", "uh", "um", "ah", "hmm", "erm", "sir", "mam",
    "maam", "sorry", "repeat", "again", "nothing", "idk", "dunno", "pass", "skip",
    "am", "let", "hear", "speaker", "audio"
}

EXPLANATION_MARKERS: Set[str] = {
    "because", "since", "therefore", "thus", "hence", "whereas", "while", "however",
    "although", "tradeoff", "tradeoffs", "advantage", "disadvantage", "prevents",
    "avoids", "ensures", "allows", "reduces", "increases", "improves", "causes",
    "instead", "example", "specifically", "first", "second", "finally", "meanwhile",
    "for instance", "so that", "in order to", "by using", "when", "if"
}


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z0-9_+#/.-]+", " ", (text or "").lower())).strip()


def tokenize_words(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z0-9_+#-]+", (text or "").lower())


def content_tokens(text: str) -> List[str]:
    return [
        t for t in tokenize_words(text)
        if len(t) >= 2 and t not in STOP_WORDS and t not in FILLER_WORDS
    ]


def _token_matches_question(token: str, q_tokens: Set[str]) -> bool:
    if token in q_tokens:
        return True
    for qt in q_tokens:
        if len(token) >= 5 and len(qt) >= 5 and token[:5] == qt[:5]:
            return True
        if len(token) >= 4 and len(qt) >= 4:
            if SequenceMatcher(None, token, qt).ratio() >= 0.78:
                return True
    return False


def _word_bigrams(tokens: List[str]) -> Set[Tuple[str, str]]:
    if len(tokens) < 2:
        return set()
    return {(tokens[i], tokens[i + 1]) for i in range(len(tokens) - 1)}


def analyze_code_submission(answer_text: str, starter_code: str = "") -> Dict[str, Any]:
    """Analyzes Python / code submissions beyond template boilerplate."""
    raw = (answer_text or "").strip()
    starter = (starter_code or "").strip()

    def _strip_comments_and_blank(src: str) -> List[str]:
        out = []
        for line in src.splitlines():
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("//"):
                continue
            out.append(s)
        return out

    ans_lines = _strip_comments_and_blank(raw)
    starter_lines = set(_strip_comments_and_blank(starter))
    novel_lines = [ln for ln in ans_lines if ln not in starter_lines and ln != "pass"]

    ast_valid = 0.0
    meaningful_nodes = 0
    if raw:
        try:
            tree = ast.parse(raw)
            ast_valid = 1.0
            for node in ast.walk(tree):
                if isinstance(node, (ast.Return, ast.Assign, ast.AugAssign, ast.If, ast.For, ast.While, ast.With, ast.Try, ast.Raise, ast.Call)):
                    meaningful_nodes += 1
        except SyntaxError:
            ast_valid = 0.0
            # Approximate non-Python code logic tokens if syntax isn't Python
            meaningful_nodes = len(re.findall(r"\b(return|if|else|for|while|switch|try|catch|throw)\b", raw))

    # Subtract starter AST ops if starter parses
    starter_ops = 0
    if starter:
        try:
            st_tree = ast.parse(starter)
            for node in ast.walk(st_tree):
                if isinstance(node, (ast.Return, ast.Assign, ast.AugAssign, ast.If, ast.For, ast.While, ast.With, ast.Try, ast.Raise, ast.Call)):
                    starter_ops += 1
        except SyntaxError:
            pass

    novel_ops = max(0, meaningful_nodes - starter_ops)
    novel_line_ratio = len(novel_lines) / max(len(ans_lines), 1)
    is_stub = (len(novel_lines) == 0) or (novel_ops == 0 and len(novel_lines) <= 1)

    return {
        "ast_valid": ast_valid,
        "novel_code_lines": len(novel_lines),
        "novel_ast_ops": novel_ops,
        "novel_line_ratio": novel_line_ratio,
        "is_stub": is_stub,
    }


def extract_evaluation_features(
    question_text: str,
    answer_text: str,
    starter_code: str = "",
) -> Tuple[Dict[str, float], Dict[str, Any]]:
    """
    Computes domain, novelty, echo-detection, semantic, and structural features for ML scoring.
    Returns (numeric_features_dict, diagnostic_metadata_dict).
    """
    rubric = match_rubric(question_text)
    raw_answer = (answer_text or "").strip()
    norm_q = normalize_text(question_text)
    norm_a = normalize_text(raw_answer)

    all_a_words = tokenize_words(raw_answer)
    word_count = len(all_a_words)
    unique_a_words = set(all_a_words)
    lexical_diversity = len(unique_a_words) / max(word_count, 1)

    filler_count = sum(1 for w in all_a_words if w in FILLER_WORDS)
    filler_ratio = filler_count / max(word_count, 1)

    q_content = content_tokens(question_text)
    q_content_set = set(q_content)
    a_content = content_tokens(raw_answer)
    a_content_unique = set(a_content)

    # Separate answer tokens into question-echoed vs genuinely novel tokens
    echoed_tokens = [t for t in a_content if _token_matches_question(t, q_content_set)]
    novel_tokens = [t for t in a_content if not _token_matches_question(t, q_content_set)]
    novel_unique = set(novel_tokens)

    novel_token_count = float(len(novel_unique))
    novel_token_ratio = len(novel_tokens) / max(len(a_content), 1) if a_content else 0.0
    echo_token_ratio = len(echoed_tokens) / max(len(a_content), 1) if a_content else 0.0

    seq_similarity = SequenceMatcher(None, norm_a, norm_q).ratio() if (norm_a and norm_q) else 0.0
    q_bigrams = _word_bigrams(tokenize_words(question_text))
    a_bigrams = _word_bigrams(all_a_words)
    bigram_containment = len(a_bigrams.intersection(q_bigrams)) / max(len(a_bigrams), 1) if a_bigrams else 0.0

    # Novel text only (for rubric & semantic similarity without rewarding copied prompt words)
    novel_answer_text = " ".join(novel_tokens)
    q_overlap_ratio = len(set(echoed_tokens)) / max(len(q_content_set), 1)

    # Check solution concept rubric coverage on the ENTIRE answer (for domain alignment)
    # AND specifically on novel concepts not already in the prompt!
    solution_concepts = rubric["solution_concepts"]
    a_lower = raw_answer.lower()
    matched_concepts = [
        c for c in solution_concepts
        if (re.search(r"\b" + re.escape(c) + r"\b", a_lower) if c.replace(" ", "").isalnum() else c in a_lower)
    ]
    novel_concepts = [
        c for c in matched_concepts
        if c not in norm_q
    ]
    rubric_coverage = min(1.0, len(set(novel_concepts)) / max(min(len(solution_concepts), 6), 1))

    # Reference answer overlap using novel tokens (ignores prompt words)
    ref_tokens = set(content_tokens(rubric["reference_answer"])) - q_content_set
    ref_overlap = len(novel_unique.intersection(ref_tokens)) / max(min(len(ref_tokens), 12), 1)

    # Explanation depth & sentence structure
    exp_hits = sum(
        1 for marker in EXPLANATION_MARKERS
        if (marker in a_lower if " " in marker else marker in unique_a_words)
    )
    explanation_ratio = min(1.0, exp_hits / 4.0)
    sentence_count = float(len([s for s in re.split(r"[.!?\n]+", raw_answer) if len(s.strip()) >= 8]))

    # Contradiction / factual misconception check
    misconception_hits = sum(1 for pat in rubric.get("misconceptions", []) if re.search(pat, a_lower))

    # Code submission metrics
    is_coding = 1.0 if rubric.get("is_coding") else 0.0
    if is_coding:
        code_info = analyze_code_submission(raw_answer, starter_code)
    else:
        code_info = {"ast_valid": 0.0, "novel_code_lines": 0, "novel_ast_ops": 0, "novel_line_ratio": 0.0, "is_stub": False}

    # Explicit question-echo detection
    is_question_echo = (
        not is_coding
        and word_count >= 4
        and (
            seq_similarity >= 0.62
            or (bigram_containment >= 0.45 and novel_token_count <= 3)
            or (echo_token_ratio >= 0.72 and novel_token_count <= 3)
            or (len(a_content) >= 5 and novel_token_ratio < 0.25 and q_overlap_ratio >= 0.35)
        )
    )

    is_audio_check_phrase = any(
        p in norm_a for p in ("hear me", "am i audible", "mic test", "testing mic", "test mic", "check audio")
    )
    is_audio_check_or_filler = (
        word_count < 4
        or (is_audio_check_phrase and len(novel_concepts) == 0)
        or (filler_ratio >= 0.45 and len(novel_concepts) == 0)
        or (word_count >= 8 and lexical_diversity <= 0.30 and len(novel_concepts) == 0)
    )

    is_off_topic = (
        not is_question_echo
        and not is_audio_check_or_filler
        and not is_coding
        and len(novel_concepts) == 0
        and ref_overlap == 0.0
        and q_overlap_ratio < 0.12
    )

    features = {
        "word_count_log": math.log1p(word_count),
        "novel_token_count_log": math.log1p(novel_token_count),
        "novel_token_ratio": float(novel_token_ratio),
        "echo_token_ratio": float(echo_token_ratio),
        "seq_similarity": float(seq_similarity),
        "bigram_containment": float(bigram_containment),
        "q_overlap_ratio": float(q_overlap_ratio),
        "rubric_coverage": float(rubric_coverage),
        "ref_overlap": float(ref_overlap),
        "explanation_ratio": float(explanation_ratio),
        "lexical_diversity": float(lexical_diversity),
        "filler_ratio": float(filler_ratio),
        "sentence_count_log": math.log1p(sentence_count),
        "misconception_flag": 1.0 if misconception_hits > 0 else 0.0,
        "is_coding": is_coding,
        "code_ast_valid": float(code_info["ast_valid"]),
        "code_novel_ops_log": math.log1p(code_info["novel_ast_ops"]),
        "code_novel_line_ratio": float(code_info["novel_line_ratio"]),
        "code_is_stub": 1.0 if (is_coding and code_info["is_stub"]) else 0.0,
        "is_echo_flag": 1.0 if is_question_echo else 0.0,
    }

    meta = {
        "rubric_id": rubric["id"],
        "reference_answer": rubric["reference_answer"],
        "novel_answer_text": novel_answer_text,
        "word_count": word_count,
        "novel_token_count": int(novel_token_count),
        "novel_concepts": sorted(set(novel_concepts)),
        "is_question_echo": is_question_echo,
        "is_audio_check_or_filler": is_audio_check_or_filler,
        "is_off_topic": is_off_topic,
        "is_coding": bool(is_coding),
        "code_is_stub": bool(is_coding and code_info["is_stub"]),
        "misconception_hits": misconception_hits,
        "seq_similarity": round(seq_similarity, 3),
    }

    return features, meta
