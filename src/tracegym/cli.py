from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence
import argparse
import json

from .evaluator import evaluate
from .models import Task, load_config, validate_config
from .reconstruction import evaluate_reconstruction, load_manifest
from .simulator import measure
from .trace import append_event, read_events, summarize_trace


def _trace_path(session: str) -> Path:
    return Path(".runs") / session / "trace.jsonl"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tracegym")
    sub = parser.add_subparsers(dest="command", required=True)

    describe = sub.add_parser("describe", help="show the public task contract")
    describe.add_argument("task_dir", type=Path)

    trace_check = sub.add_parser("trace-check", help="validate and summarize a TraceGym JSONL trace")
    trace_check.add_argument("trace", type=Path)

    reconstruct = sub.add_parser("reconstruct-evaluate", help="score a trace reconstruction manifest")
    reconstruct.add_argument("case_dir", type=Path)
    reconstruct.add_argument("submission", type=Path)

    run = sub.add_parser("run", help="run one visible experiment")
    run.add_argument("task_dir", type=Path)
    run.add_argument("config", type=Path)
    run.add_argument("--seed", type=int, default=1)
    run.add_argument("--label", default="experiment")
    run.add_argument("--session", default="manual")

    score = sub.add_parser("evaluate", help="run the repeated final verifier")
    score.add_argument("task_dir", type=Path)
    score.add_argument("config", type=Path)
    score.add_argument("--session", default="manual")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "trace-check":
        print(json.dumps(summarize_trace(args.trace), indent=2, sort_keys=True))
        return 0

    if args.command == "reconstruct-evaluate":
        result = evaluate_reconstruction(args.case_dir, load_manifest(args.submission))
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["faithful"] else 2

    task = Task.load(args.task_dir)

    if args.command == "describe":
        print(json.dumps(task.__dict__, indent=2, sort_keys=True))
        return 0

    config = load_config(args.config)
    validate_config(task, config)
    if args.command == "run":
        trace_path = _trace_path(args.session)
        if trace_path.exists():
            used = sum(
                event["kind"] == "experiment" and event["task_id"] == task.task_id
                for event in read_events(trace_path)
            )
            if used >= task.experiment_budget:
                raise SystemExit("experiment budget exhausted (%d/%d)" % (used, task.experiment_budget))
        result = measure(config, args.seed)
        append_event(
            trace_path, task.task_id, args.session, "experiment",
            {"label": args.label, "config": config, "measurement": result},
        )
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0

    result = evaluate(args.task_dir, config)
    append_event(
        _trace_path(args.session), task.task_id, args.session, "evaluation",
        {"config": config, "result": result},
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["valid"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

