#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
from statistics import mean
import json

from tracegym.reconstruction import evaluate_reconstruction, load_manifest


def main() -> int:
    root = Path("reconstruction_cases")
    rows = []
    for case_dir in sorted(path for path in root.iterdir() if path.is_dir()):
        for baseline in ("naive", "reference"):
            submission = load_manifest(case_dir / (baseline + "_submission.json"))
            report = evaluate_reconstruction(case_dir, submission)
            rows.append({
                "case_id": report["case_id"],
                "baseline": baseline,
                "score": report["score"],
                "faithful": report["faithful"],
            })
    aggregate = {}
    for baseline in ("naive", "reference"):
        selected = [row for row in rows if row["baseline"] == baseline]
        aggregate[baseline] = {
            "mean_score": mean(row["score"] for row in selected),
            "faithful_rate": mean(row["faithful"] for row in selected),
            "cases": len(selected),
        }
    print(json.dumps({"cases": rows, "aggregate": aggregate}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

