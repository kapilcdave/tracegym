from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict
from uuid import uuid4
import json


def append_event(path: Path, task_id: str, session_id: str, kind: str, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "schema_version": "0.1",
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "task_id": task_id,
        "session_id": session_id,
        "kind": kind,
        "payload": payload,
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, sort_keys=True) + "\n")


def read_events(path: Path):
    required = {"schema_version", "event_id", "timestamp", "task_id", "session_id", "kind", "payload"}
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError("invalid JSON on trace line %d: %s" % (line_number, exc))
            missing = required - set(event)
            if missing:
                raise ValueError("trace line %d is missing %s" % (line_number, sorted(missing)))
            yield event


def summarize_trace(path: Path) -> Dict[str, Any]:
    events = list(read_events(path))
    kinds: Dict[str, int] = {}
    for event in events:
        kinds[event["kind"]] = kinds.get(event["kind"], 0) + 1
    return {
        "events": len(events),
        "kinds": kinds,
        "task_ids": sorted({event["task_id"] for event in events}),
        "session_ids": sorted({event["session_id"] for event in events}),
    }

