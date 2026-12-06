"""Declarative task loader backed by `checks.json` (`src/harness/checker.py`)."""
from __future__ import annotations

from pathlib import Path

from src.harness.checker import DeclarativeTaskAdapter


def load(experiment: Path, task: dict | None = None) -> DeclarativeTaskAdapter:
    """Load and task-match the declarative ground-truth adapter from `<experiment>/checks.json`."""
    checks_path = experiment / "checks.json"
    if not checks_path.is_file():
        raise FileNotFoundError(
            f"Missing {checks_path}; generate task artifacts via "
            "`src.contracts.pipeline` or `src.contracts.layer2.synthesize_checks`."
        )
    adapter = DeclarativeTaskAdapter(checks_path)
    if task is not None and adapter.spec.get("task_id") != task.get("task_id"):
        raise ValueError(
            f"checks.json task_id {adapter.spec.get('task_id')!r} does not match task.json {task.get('task_id')!r}"
        )
    return adapter
