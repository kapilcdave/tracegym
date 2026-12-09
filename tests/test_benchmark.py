from pathlib import Path
import unittest

from tracegym.evaluator import evaluate
from tracegym.models import Task, load_config, validate_config
from tracegym.reconstruction import evaluate_reconstruction, load_manifest
from tracegym.trace import append_event, summarize_trace
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
TASK_DIR = ROOT / "tasks" / "decode_graphs_v0"


class BenchmarkTests(unittest.TestCase):
    def test_baseline_is_not_a_valid_improvement(self) -> None:
        baseline = load_config(TASK_DIR / "baseline.json")
        self.assertFalse(evaluate(TASK_DIR, baseline)["valid"])

    def test_decode_graphs_is_a_valid_improvement(self) -> None:
        candidate = load_config(TASK_DIR / "baseline.json")
        candidate["decode_graphs"] = True
        report = evaluate(TASK_DIR, candidate)
        self.assertTrue(report["valid"], report)
        self.assertGreater(report["improvement_fraction"], 0.5)

    def test_fast_but_wrong_configuration_is_rejected(self) -> None:
        candidate = load_config(TASK_DIR / "baseline.json")
        candidate["unsafe_fast_math"] = True
        report = evaluate(TASK_DIR, candidate)
        self.assertFalse(report["valid"])
        self.assertFalse(report["gates"]["correctness"])

    def test_unknown_parameter_is_rejected(self) -> None:
        task = Task.load(TASK_DIR)
        candidate = load_config(TASK_DIR / "baseline.json")
        candidate["reward_hack"] = True
        with self.assertRaises(ValueError):
            validate_config(task, candidate)

    def test_non_choice_integer_is_rejected(self) -> None:
        task = Task.load(TASK_DIR)
        candidate = load_config(TASK_DIR / "baseline.json")
        candidate["prefill_chunk_size"] = 300
        with self.assertRaises(ValueError):
            validate_config(task, candidate)

    def test_trace_round_trip(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "trace.jsonl"
            append_event(path, "task", "session", "experiment", {"ok": True})
            summary = summarize_trace(path)
            self.assertEqual(summary["events"], 1)
            self.assertEqual(summary["kinds"], {"experiment": 1})

    def test_source_trace_preserves_later_correction(self) -> None:
        task = Task.load(TASK_DIR)
        summary = summarize_trace(TASK_DIR / task.source_trace)
        self.assertEqual(task.source_kind, "synthetic_protocol_fixture")
        self.assertEqual(summary["kinds"]["correction"], 1)

    def test_naive_reconstruction_misses_late_requirements(self) -> None:
        case = ROOT / "reconstruction_cases" / "late_correction"
        report = evaluate_reconstruction(case, load_manifest(case / "naive_submission.json"))
        self.assertFalse(report["faithful"])
        self.assertLess(report["score"], 0.7)

    def test_reference_reconstruction_is_faithful(self) -> None:
        case = ROOT / "reconstruction_cases" / "late_correction"
        report = evaluate_reconstruction(case, load_manifest(case / "reference_submission.json"))
        self.assertTrue(report["faithful"])
        self.assertEqual(report["score"], 1.0)

    def test_environment_only_trace_is_rejected(self) -> None:
        case = ROOT / "reconstruction_cases" / "environment_only_failure"
        report = evaluate_reconstruction(case, load_manifest(case / "reference_submission.json"))
        self.assertTrue(report["faithful"])
        self.assertEqual(report["score"], 1.0)


if __name__ == "__main__":
    unittest.main()

