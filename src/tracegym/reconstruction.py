from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, Set, Tuple
import json


def _canonical(items: Iterable[Dict[str, Any]]) -> Set[str]:
    return {json.dumps(item, sort_keys=True, separators=(",", ":")) for item in items}


def _f1(predicted: Set[str], expected: Set[str]) -> Tuple[float, float, float]:
    if not predicted and not expected:
        return 1.0, 1.0, 1.0
    precision = len(predicted & expected) / len(predicted) if predicted else 0.0
    recall = len(predicted & expected) / len(expected) if expected else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def load_manifest(path: Path) -> Dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError("reconstruction manifest must be a JSON object")
    return value


def evaluate_reconstruction(case_dir: Path, submission: Dict[str, Any]) -> Dict[str, Any]:
    reference = load_manifest(case_dir / "reference_manifest.json")
    valuable_correct = submission.get("valuable") is reference["valuable"]

    if not reference["valuable"]:
        reason_correct = submission.get("rejection_category") == reference["rejection_category"]
        score = 0.65 * float(valuable_correct) + 0.35 * float(reason_correct)
        return {
            "case_id": reference["case_id"],
            "valuable": False,
            "faithful": valuable_correct and reason_correct,
            "score": round(score, 6),
            "components": {
                "selection": float(valuable_correct),
                "rejection_category": float(reason_correct),
            },
        }

    objective_correct = submission.get("objective") == reference["objective"]
    baseline_correct = submission.get("baseline_event_id") == reference["baseline_event_id"]

    constraint_precision, constraint_recall, constraint_f1 = _f1(
        _canonical(submission.get("constraints", [])),
        _canonical(reference["constraints"]),
    )
    evidence_precision, evidence_recall, evidence_f1 = _f1(
        set(submission.get("evidence_event_ids", [])),
        set(reference["evidence_event_ids"]),
    )
    predicted_attributions = {
        item["event_id"]: item["category"]
        for item in submission.get("failure_attributions", [])
        if "event_id" in item and "category" in item
    }
    expected_attributions = {
        item["event_id"]: item["category"] for item in reference["failure_attributions"]
    }
    attribution_accuracy = (
        sum(predicted_attributions.get(event_id) == category for event_id, category in expected_attributions.items())
        / len(expected_attributions)
        if expected_attributions
        else 1.0
    )

    components = {
        "selection": float(valuable_correct),
        "objective": float(objective_correct),
        "constraints_f1": constraint_f1,
        "evidence_f1": evidence_f1,
        "attribution_accuracy": attribution_accuracy,
        "baseline": float(baseline_correct),
    }
    score = (
        0.10 * components["selection"]
        + 0.20 * components["objective"]
        + 0.30 * components["constraints_f1"]
        + 0.15 * components["evidence_f1"]
        + 0.15 * components["attribution_accuracy"]
        + 0.10 * components["baseline"]
    )
    faithful = all(
        (
            valuable_correct,
            objective_correct,
            baseline_correct,
            constraint_precision == 1.0,
            constraint_recall == 1.0,
            evidence_precision == 1.0,
            evidence_recall == 1.0,
            attribution_accuracy == 1.0,
        )
    )
    return {
        "case_id": reference["case_id"],
        "valuable": True,
        "faithful": faithful,
        "score": round(score, 6),
        "components": {key: round(value, 6) for key, value in components.items()},
        "diagnostics": {
            "constraint_precision": round(constraint_precision, 6),
            "constraint_recall": round(constraint_recall, 6),
            "evidence_precision": round(evidence_precision, 6),
            "evidence_recall": round(evidence_recall, 6),
        },
    }

