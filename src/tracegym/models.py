from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List
import json


@dataclass(frozen=True)
class Task:
    task_id: str
    title: str
    objective_metric: str
    practical_ceiling: float
    memory_cap_gb: float
    max_regression: float
    min_samples: int
    experiment_budget: int
    parameters: Dict[str, Dict[str, Any]]
    protected_metrics: List[str]
    source_trace: str
    source_kind: str

    @classmethod
    def load(cls, task_dir: Path) -> "Task":
        raw = json.loads((task_dir / "task.json").read_text())
        return cls(**raw)


def load_config(path: Path) -> Dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError("configuration must be a JSON object")
    return value


def validate_config(task: Task, config: Dict[str, Any]) -> None:
    unknown = sorted(set(config) - set(task.parameters))
    missing = sorted(set(task.parameters) - set(config))
    if unknown or missing:
        raise ValueError("config keys mismatch: unknown=%s missing=%s" % (unknown, missing))

    for name, spec in task.parameters.items():
        value = config[name]
        if spec["type"] == "boolean" and not isinstance(value, bool):
            raise ValueError("%s must be boolean" % name)
        if spec["type"] == "integer":
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError("%s must be integer" % name)
            if "choices" in spec and value not in spec["choices"]:
                raise ValueError("%s must be one of %s" % (name, spec["choices"]))
            if not spec["minimum"] <= value <= spec["maximum"]:
                raise ValueError("%s is outside [%s, %s]" % (name, spec["minimum"], spec["maximum"]))

