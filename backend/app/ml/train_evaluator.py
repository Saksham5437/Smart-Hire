"""
Trains, cross-validates, and evaluates the SmartHire Answer Evaluation ML Model
against held-out unseen test cases, then persists the finalized model artifact.
Usage: python backend/app/ml/train_evaluator.py
"""
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT_DIR))

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, mean_absolute_error
from sklearn.model_selection import StratifiedKFold

from backend.app.ml.dataset import TRAIN_SAMPLES, TEST_SAMPLES
from backend.app.ml.answer_evaluator_model import (
    MODEL_PATH,
    train_answer_evaluator_model,
    predict_answer_evaluation,
)


def evaluate_cross_validation():
    print("Running 4-Fold Stratified Cross-Validation on TRAIN_SAMPLES...")
    y_tiers = np.array([s["tier"] for s in TRAIN_SAMPLES])
    skf = StratifiedKFold(n_splits=4, shuffle=True, random_state=42)

    cv_preds = []
    cv_true = []
    cv_overall_true = []
    cv_overall_pred = []

    for train_idx, val_idx in skf.split(TRAIN_SAMPLES, y_tiers):
        fold_train = [TRAIN_SAMPLES[i] for i in train_idx]
        fold_val = [TRAIN_SAMPLES[i] for i in val_idx]
        fold_model = train_answer_evaluator_model(fold_train, save_path=None)

        for sample in fold_val:
            pred = predict_answer_evaluation(
                sample["question"],
                sample["answer"],
                sample.get("starter_code", ""),
                bundle=fold_model,
            )
            cv_preds.append(pred["quality_tier"])
            cv_true.append(sample["tier"])
            true_overall = (
                sample["relevance"] * 0.35
                + sample["correctness"] * 0.30
                + sample["completeness"] * 0.20
                + sample["skill_alignment"] * 0.15
            )
            cv_overall_true.append(true_overall)
            cv_overall_pred.append(pred["overall"])

    cv_acc = accuracy_score(cv_true, cv_preds)
    cv_mae = mean_absolute_error(cv_overall_true, cv_overall_pred)
    print(f"CV Tier Accuracy: {cv_acc * 100:.1f}% | CV Overall Score MAE: {cv_mae:.2f} pts")
    print(classification_report(cv_true, cv_preds, zero_division=0))


def evaluate_held_out_test(model):
    print("\nEvaluating finalized model on held-out TEST_SAMPLES...")
    passed = 0
    y_true = []
    y_pred = []

    for i, sample in enumerate(TEST_SAMPLES, start=1):
        res = predict_answer_evaluation(
            sample["question"],
            sample["answer"],
            sample.get("starter_code", ""),
            bundle=model,
        )
        y_true.append(sample["tier"])
        y_pred.append(res["quality_tier"])

        ok = True
        if "expected_max" in sample and res["overall"] > sample["expected_max"]:
            ok = False
        if "expected_min" in sample and res["overall"] < sample["expected_min"]:
            ok = False
        if ok:
            passed += 1

        status = "PASS" if ok else "FAIL"
        print(
            f"  [{status}] Test #{i:02d} | true={sample['tier']:21s} pred={res['quality_tier']:21s} "
            f"| overall={res['overall']:5.1f}% | {res['feedback'][:70]}"
        )

    test_acc = accuracy_score(y_true, y_pred)
    print(f"\nHeld-out Test Tier Accuracy: {test_acc * 100:.1f}% ({passed}/{len(TEST_SAMPLES)} score-range assertions passed)")
    if passed != len(TEST_SAMPLES):
        raise SystemExit("One or more held-out test assertions failed!")


if __name__ == "__main__":
    evaluate_cross_validation()
    final_model = train_answer_evaluator_model(TRAIN_SAMPLES, save_path=MODEL_PATH)
    print(f"\nSaved finalized model artifact to: {MODEL_PATH}")
    evaluate_held_out_test(final_model)
