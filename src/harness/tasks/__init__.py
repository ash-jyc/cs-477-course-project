"""Per-task adapters: what a task's run needs beyond the generic runner (src/harness/run.py).

Each adapter module (named after task.json's task_id) provides:
  cookies(task) -> list[dict]                      session cookies seeded into the contained browser
  prepare(task, run_dir, arm) -> dict              run-specific fields (e.g. a fresh upload file); may set
                                                   "input_dir", a directory the verbs server may read
  ground_truth(task, rendered, session) -> dict    host-side ground truth; `session.call(verb, args)` runs a
                                                   verb in a separate scripted browser (launched on first use)
  check(task, rendered, before, after, events) -> dict   {"satisfied", "files": {name: json}, ...}
  redactions(before) -> dict[str, str]             strings to replace in the committed run (e.g. account e-mail)
  footprint_plan(task, inputs) -> list[(verb, args)]     scripted conformance calls (src/harness/footprints.py)
"""
from __future__ import annotations

import importlib
from types import ModuleType


def load(task: dict) -> ModuleType:
    return importlib.import_module(f"src.harness.tasks.{task['task_id']}")
