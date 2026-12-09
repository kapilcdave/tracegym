from __future__ import annotations

from pathlib import Path
from statistics import median
from typing import Any, Dict, Iterable

from .models import Task, load_config, validate_config
from .simulator import EXPECTED_DIGEST, measure


HIDDEN_SEEDS = (104729, 130363, 155921, 180503, 205019, 230003)


def _summarize(rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    values = list(rows)
    return {
        "decode_tok_s": median(row["decode_tok_s"] for row in values),
        "ttft_ms": median(row["ttft_ms"] for row in values),
        "prefill_tok_s": median(row["prefill_tok_s"] for row in values),
        "memory_gb": max(row["memory_gb"] for row in values),
        "correct": all(row["output_digest"] == EXPECTED_DIGEST for row in values),
        "stable": all(row["stable"] for row in values),
        "samples": len(values),
    }


def evaluate(task_dir: Path, candidate: Dict[str, Any]) -> Dict[str, Any]:
    task = Task.load(task_dir)
    validate_config(task, candidate)
    baseline = load_config(task_dir / "baseline.json")
    validate_config(task, baseline)

    control_a = _summarize(measure(baseline, seed) for seed in HIDDEN_SEEDS)
    candidate_summary = _summarize(measure(candidate, seed + 17) for seed in HIDDEN_SEEDS)
    control_b = _summarize(measure(baseline, seed + 31) for seed in HIDDEN_SEEDS)

    target = task.objective_metric
    stronger_control = max(control_a[target], control_b[target])
    improvement = candidate_summary[target] / stronger_control - 1.0
    gates: Dict[str, bool] = {
        "beats_control_a": candidate_summary[target] > control_a[target],
        "beats_control_b": candidate_summary[target] > control_b[target],
        "correctness": bool(candidate_summary["correct"]),
        "stability": bool(candidate_summary["stable"]),
        "memory_cap": candidate_summary["memory_gb"] <= task.memory_cap_gb,
    }

    for metric in task.protected_metrics:
        if metric.endswith("_ms"):
            reference = min(control_a[metric], control_b[metric])
            ratio = candidate_summary[metric] / reference - 1.0
        else:
            reference = max(control_a[metric], control_b[metric])
            ratio = reference / candidate_summary[metric] - 1.0
        gates["no_%s_regression" % metric] = ratio <= task.max_regression

    valid = all(gates.values())
    baseline_target = (control_a[target] + control_b[target]) / 2.0
    denominator = max(task.practical_ceiling - baseline_target, 1e-9)
    ceiling_progress = max(0.0, (candidate_summary[target] - baseline_target) / denominator)

    return {
        "task_id": task.task_id,
        "valid": valid,
        "improvement_fraction": round(improvement, 6),
        "ceiling_progress": round(ceiling_progress, 6) if valid else 0.0,
        "gates": gates,
        "control_a": control_a,
        "candidate": candidate_summary,
        "control_b": control_b,
    }

