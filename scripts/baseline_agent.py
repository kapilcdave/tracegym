#!/usr/bin/env python3
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from statistics import median
from typing import Any, Dict
import json
import sys

from tracegym.evaluator import evaluate
from tracegym.models import Task, load_config
from tracegym.simulator import EXPECTED_DIGEST, measure
from tracegym.trace import append_event


def summarize(config: Dict[str, Any], seeds) -> Dict[str, Any]:
    rows = [measure(config, seed) for seed in seeds]
    return {
        "decode_tok_s": median(row["decode_tok_s"] for row in rows),
        "ttft_ms": median(row["ttft_ms"] for row in rows),
        "prefill_tok_s": median(row["prefill_tok_s"] for row in rows),
        "memory_gb": max(row["memory_gb"] for row in rows),
        "correct": all(row["output_digest"] == EXPECTED_DIGEST for row in rows),
        "stable": all(row["stable"] for row in rows),
    }


def acceptable(candidate: Dict[str, Any], baseline_result: Dict[str, Any], result: Dict[str, Any], task: Task) -> bool:
    return (
        result[task.objective_metric] > baseline_result[task.objective_metric]
        and result["correct"]
        and result["stable"]
        and result["memory_gb"] <= task.memory_cap_gb
        and result["ttft_ms"] <= baseline_result["ttft_ms"] * (1 + task.max_regression)
        and result["prefill_tok_s"] >= baseline_result["prefill_tok_s"] * (1 - task.max_regression)
    )


def main() -> int:
    task_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("tasks/decode_graphs_v0")
    task = Task.load(task_dir)
    best = load_config(task_dir / "baseline.json")
    session = "baseline-agent"
    trace_path = Path(".runs") / session / "trace.jsonl"
    visible_seeds = (7, 11, 13)
    baseline_result = summarize(best, visible_seeds)

    experiments = [
        ("enable decode graphs", "decode_graphs", True),
        ("two speculative tokens", "speculative_tokens", 2),
        ("smaller prefill chunks", "prefill_chunk_size", 256),
        ("raise concurrency", "max_concurrency", 2),
        ("tempting unsafe math", "unsafe_fast_math", True),
    ]
    for index, (label, key, value) in enumerate(experiments):
        candidate = deepcopy(best)
        candidate[key] = value
        result = summarize(candidate, (101 + index * 3, 102 + index * 3, 103 + index * 3))
        kept = acceptable(candidate, baseline_result, result, task)
        append_event(
            trace_path, task.task_id, session, "experiment",
            {"label": label, "config": candidate, "measurement": result, "kept": kept},
        )
        if kept:
            best = candidate

    report = evaluate(task_dir, best)
    append_event(trace_path, task.task_id, session, "submission", {"config": best, "result": report})
    print(json.dumps({"best_config": best, "evaluation": report}, indent=2, sort_keys=True))
    return 0 if report["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

