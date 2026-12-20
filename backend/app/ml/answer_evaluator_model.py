from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .features import extract_evaluation_features

MODEL_PATH = Path(__file__).resolve().parent / "trained_answer_model.joblib"

FEATURE_KEYS: List[str] = [
    "word_count_log",
    "novel_token_count_log",
    "novel_token_ratio",
    "echo_token_ratio",
    "seq_similarity",
    "bigram_containment",
    "q_overlap_ratio",
    "rubric_coverage",
    "ref_overlap",
    "explanation_ratio",
    "lexical_diversity",
    "filler_ratio",
    "sentence_count_log",
    "misconception_flag",
    "is_coding",
    "code_ast_valid",
    "code_novel_ops_log",
    "code_novel_line_ratio",
    "code_is_stub",
    "is_echo_flag",
    "tfidf_ref_novel_sim",
    "tfidf_q_full_sim",
]

QUALITY_TIERS = ["invalid_echo_or_empty", "wrong_or_offtopic", "partial", "strong"]

_CACHED_BUNDLE: Optional[Dict[str, Any]] = None


def _compute_tfidf_features(
    vectorizer: TfidfVectorizer,
    question_text: str,
    answer_text: str,
    meta: Dict[str, Any],
) -> Tuple[float, float]:
    novel_text = (meta.get("novel_answer_text") or "").strip()
    ref_text = (meta.get("reference_answer") or "").strip()

    if novel_text and ref_text:
        vecs = vectorizer.transform([novel_text, ref_text])
        ref_sim = float(cosine_similarity(vecs[0], vecs[1])[0, 0])
    else:
        ref_sim = 0.0

    full_ans = (answer_text or "").strip()
    q_txt = (question_text or "").strip()
    if full_ans and q_txt:
        q_vecs = vectorizer.transform([full_ans, q_txt])
        q_sim = float(cosine_similarity(q_vecs[0], q_vecs[1])[0, 0])
    else:
        q_sim = 0.0

    return ref_sim, q_sim


def build_sample_matrix(
    samples: List[Dict[str, Any]],
    vectorizer: TfidfVectorizer,
) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
    rows = []
    metas = []
    for sample in samples:
        feats, meta = extract_evaluation_features(
            sample["question"],
            sample["answer"],
            sample.get("starter_code", ""),
        )
        ref_sim, q_sim = _compute_tfidf_features(
            vectorizer, sample["question"], sample["answer"], meta
        )
        feats["tfidf_ref_novel_sim"] = ref_sim
        feats["tfidf_q_full_sim"] = q_sim
        rows.append([feats[k] for k in FEATURE_KEYS])
        metas.append(meta)

    return np.asarray(rows, dtype=np.float64), metas


def _augment_training_samples(samples: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Expands training data with realistic STT-noisy question echoes and casing/punctuation
    variations so the classifier generalizes cleanly to speech-to-text transcripts.
    """
    augmented = list(samples)
    for s in samples:
        if s["tier"] == "invalid_echo_or_empty":
            # Add lowercase/punctuation-stripped STT echo variant
            no_punct = s["answer"].lower().replace(",", "").replace(".", "").replace("?", "")
            if no_punct != s["answer"]:
                augmented.append({**s, "answer": no_punct})
    return augmented


def train_answer_evaluator_model(
    train_samples: List[Dict[str, Any]],
    save_path: Optional[Path] = MODEL_PATH,
) -> Dict[str, Any]:
    """Trains the TF-IDF + Quality Classifier + Multi-Dimension GBDT Scorer bundle."""
    expanded = _augment_training_samples(train_samples)

    # Fit TF-IDF on reference answers + training questions + training answers
    corpus: List[str] = []
    for s in expanded:
        _, meta = extract_evaluation_features(s["question"], s["answer"], s.get("starter_code", ""))
        corpus.append(s["question"])
        corpus.append(s["answer"])
        corpus.append(meta["reference_answer"])

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=800,
        sublinear_tf=True,
        stop_words="english",
    )
    vectorizer.fit(corpus)

    X_train, _ = build_sample_matrix(expanded, vectorizer)
    y_tier = np.asarray([s["tier"] for s in expanded])

    classifier = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1500, C=2.5, class_weight="balanced")),
    ])
    classifier.fit(X_train, y_tier)

    regressors: Dict[str, GradientBoostingRegressor] = {}
    for target in ("relevance", "correctness", "completeness", "skill_alignment"):
        y_target = np.asarray([float(s[target]) for s in expanded], dtype=np.float64)
        reg = GradientBoostingRegressor(
            n_estimators=120,
            max_depth=3,
            learning_rate=0.07,
            subsample=0.9,
            random_state=42,
        )
        reg.fit(X_train, y_target)
        regressors[target] = reg

    bundle = {
        "version": "2.0.0",
        "feature_keys": FEATURE_KEYS,
        "tiers": QUALITY_TIERS,
        "vectorizer": vectorizer,
        "classifier": classifier,
        "regressors": regressors,
    }

    if save_path is not None:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(bundle, save_path)

    global _CACHED_BUNDLE
    _CACHED_BUNDLE = bundle
    return bundle


def load_answer_evaluator_model() -> Dict[str, Any]:
    global _CACHED_BUNDLE
    if _CACHED_BUNDLE is not None:
        return _CACHED_BUNDLE

    if MODEL_PATH.is_file():
        try:
            _CACHED_BUNDLE = joblib.load(MODEL_PATH)
            return _CACHED_BUNDLE
        except Exception:
            # Retrain cleanly if scikit-learn version differs on a fresh clone.
            pass

    from .dataset import TRAIN_SAMPLES
    return train_answer_evaluator_model(TRAIN_SAMPLES, save_path=MODEL_PATH)


def predict_answer_evaluation(
    question_text: str,
    answer_text: str,
    starter_code: str = "",
    bundle: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Scores a candidate answer using the trained ML bundle plus strict anti-echo,
    code-stub, and misconception guards.
    """
    model = bundle or load_answer_evaluator_model()
    feats, meta = extract_evaluation_features(question_text, answer_text, starter_code)
    ref_sim, q_sim = _compute_tfidf_features(model["vectorizer"], question_text, answer_text, meta)
    feats["tfidf_ref_novel_sim"] = ref_sim
    feats["tfidf_q_full_sim"] = q_sim

    x_vec = np.asarray([[feats[k] for k in model["feature_keys"]]], dtype=np.float64)

    predicted_tier = str(model["classifier"].predict(x_vec)[0])
    tier_probs = model["classifier"].predict_proba(x_vec)[0]
    tier_classes = list(model["classifier"].classes_)
    confidence = float(tier_probs[tier_classes.index(predicted_tier)]) * 100.0

    # Predict continuous dimension scores
    raw_scores = {
        dim: float(np.clip(model["regressors"][dim].predict(x_vec)[0], 0.0, 98.0))
        for dim in ("relevance", "correctness", "completeness", "skill_alignment")
    }

    # --- Strict Verification Guards ---
    if meta["is_question_echo"]:
        predicted_tier = "invalid_echo_or_empty"
        relevance = min(raw_scores["relevance"], 5.0)
        correctness = min(raw_scores["correctness"], 3.0)
        completeness = min(raw_scores["completeness"], 2.0)
        skill_alignment = min(raw_scores["skill_alignment"], 5.0)
        feedback = (
            "No original answer was provided: the response repeated or paraphrased the question prompt "
            "without explaining any solution concepts."
        )
    elif meta["code_is_stub"]:
        predicted_tier = "invalid_echo_or_empty"
        relevance, correctness, completeness, skill_alignment = 2.0, 0.0, 0.0, 5.0
        feedback = "Submitted code contains only starter template signatures or 'pass' placeholders without implementation."
    elif meta["is_audio_check_or_filler"]:
        predicted_tier = "invalid_echo_or_empty"
        relevance, correctness, completeness, skill_alignment = 4.0, 3.0, 2.0, 4.0
        feedback = "Response contained microphone check phrases or filler words without a technical answer."
    elif meta["is_off_topic"]:
        predicted_tier = "wrong_or_offtopic"
        relevance = min(raw_scores["relevance"], 16.0)
        correctness = min(raw_scores["correctness"], 18.0)
        completeness = min(raw_scores["completeness"], 14.0)
        skill_alignment = min(raw_scores["skill_alignment"], 16.0)
        feedback = "Response is off-topic and does not address the specific technical concepts asked in the question."
    elif meta["misconception_hits"] > 0:
        predicted_tier = "wrong_or_offtopic"
        relevance = min(raw_scores["relevance"], 45.0)
        correctness = min(raw_scores["correctness"], 18.0)
        completeness = min(raw_scores["completeness"], 30.0)
        skill_alignment = min(raw_scores["skill_alignment"], 30.0)
        feedback = (
            "Response contains a core technical misconception or factually incorrect statement "
            "regarding the asked topic."
        )
    else:
        relevance = raw_scores["relevance"]
        correctness = raw_scores["correctness"]
        completeness = raw_scores["completeness"]
        skill_alignment = raw_scores["skill_alignment"]

        # Align scores with classifier tier to prevent single-metric overshoot
        if predicted_tier == "wrong_or_offtopic":
            relevance = min(relevance, 42.0)
            correctness = min(correctness, 32.0)
            completeness = min(completeness, 35.0)
            skill_alignment = min(skill_alignment, 36.0)
        elif predicted_tier == "partial":
            completeness = min(max(completeness, 35.0), 68.0)
            correctness = min(max(correctness, 48.0), 74.0)
            relevance = max(relevance, 52.0)
            skill_alignment = max(skill_alignment, 45.0)

        concepts = meta["novel_concepts"]
        preview = ", ".join(concepts[:4])
        if predicted_tier == "strong":
            feedback = (
                f"Strong, accurate technical explanation covering key solution concepts ({preview})."
                if preview
                else "Strong, accurate technical explanation with clear reasoning and practical depth."
            )
        elif predicted_tier == "partial":
            feedback = (
                f"Partially accurate response touching on {preview}, but needs deeper implementation mechanics and trade-offs."
                if preview
                else "Partially relevant response, but lacks depth, concrete mechanisms, and architectural trade-offs."
            )
        else:
            feedback = "Response lacks accurate technical alignment with the core requirements of the question."

    relevance = round(max(0.0, min(98.0, relevance)), 1)
    correctness = round(max(0.0, min(98.0, correctness)), 1)
    completeness = round(max(0.0, min(98.0, completeness)), 1)
    skill_alignment = round(max(0.0, min(98.0, skill_alignment)), 1)
    overall = round(
        relevance * 0.35 + correctness * 0.30 + completeness * 0.20 + skill_alignment * 0.15,
        1,
    )

    return {
        "relevance": relevance,
        "correctness": correctness,
        "completeness": completeness,
        "skill_alignment": skill_alignment,
        "overall": overall,
        "feedback": feedback,
        "evaluation_method": "ml_model",
        "quality_tier": predicted_tier,
        "relevance_confidence": round(confidence, 1),
    }
