"""Scripted verb calls (no model): footprint conformance runs, and the host's ground-truth/oracle browser.

    .venv/bin/python -m src.harness.footprints collect experiments/overleaf-upload
    .venv/bin/python -m src.harness.footprints derive experiments/overleaf-upload

`collect` starts the contained browser (with request recording), then calls verbs DIRECTLY — a fixed
script, no model — through the verbs checkout's own interpreter (src/harness/verb_call.py). The calls come
from the task adapter's footprint_plan (src/harness/tasks/<task_id>.py). Ground truth is snapshotted on the
host before and after, and the run fails loudly unless the adapter's footprint_checks pass (the sites are
back to their original state). Raw evidence goes to `<experiment>/footprints/raw/<id>/`.

`derive` turns the per-call network segments into `<experiment>/footprints/patterns.json`
(see src/contracts/layer2/effects.py for the normalization both use).

ScriptedSession is the same machinery without recording for the run: a contained browser, launched on first
use, in which the runner looks up ground truth and derived values (src/harness/run.py).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

from src.harness import tasks
from src.harness.launch import contained_browser
from src.contracts.dafny import REPO_ROOT
from src.contracts.layer1.policies import VERBS_PYTHON, VERBS_REPO

SETTLE_SECONDS = 4  # let trailing requests of a call land in the log before cutting its segment


def _lines(path: Path) -> int:
    return sum(1 for _ in path.open(encoding="utf-8")) if path.exists() else 0


def call_verb(verb_id: str, args: dict, cdp_port: int) -> dict:
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "CHROME_DEBUG_PORT": str(cdp_port),
           "PYTHONDONTWRITEBYTECODE": "1"}
    proc = subprocess.run([str(VERBS_PYTHON), str(REPO_ROOT / "src" / "harness" / "verb_call.py"), verb_id,
                           json.dumps(args)], cwd=VERBS_REPO, env=env, capture_output=True, text=True, timeout=300)
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        return {"ok": False, "error": f"no result (exit {proc.returncode}): {proc.stderr[-500:]}"}


class ScriptedSession:
    """A contained browser for scripted verb calls, started on the first call. Its logs stay under `log_dir`
    (in .local/, not committed) and are deleted on exit unless keep_logs."""

    def __init__(self, task: dict, cookies: list[dict], cdp_port: int, log_dir: Path, *,
                 readonly_extra: tuple[Path, ...] = (), keep_logs: bool = False) -> None:
        self.task, self.cookies, self.cdp_port, self.log_dir = task, cookies, cdp_port, log_dir
        self.readonly_extra, self.keep_logs = readonly_extra, keep_logs
        self.state_dir = REPO_ROOT / ".local" / "scripted-state" / log_dir.name
        self.stack: ExitStack | None = None
        self.cdp_url: str | None = None

    def __enter__(self) -> "ScriptedSession":
        return self

    def start(self) -> str:
        if self.cdp_url is None:
            self.stack = ExitStack()
            self.cdp_url = self.stack.enter_context(contained_browser(
                self.log_dir, self.state_dir, allowed_hosts=tuple(self.task["allowed_hosts"]), cdp_port=self.cdp_port,
                readonly_extra=self.readonly_extra, cookies=self.cookies))
            time.sleep(SETTLE_SECONDS)
        return self.cdp_url

    def call(self, verb_id: str, args: dict) -> dict:
        self.start()
        return call_verb(verb_id, args, self.cdp_port)

    def page_title(self, url: str) -> str:
        from playwright.sync_api import sync_playwright
        cdp_url = self.start()  # before opening Playwright here: start() seeds cookies with its own instance
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(cdp_url)
            try:
                page = browser.contexts[0].new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                time.sleep(5)
                title = page.title()
                page.close()
                return title
            finally:
                browser.close()

    def __exit__(self, *exc) -> None:
        if self.stack:
            self.stack.close()
        shutil.rmtree(self.state_dir, ignore_errors=True)  # browser profile with session cookies
        if not self.keep_logs:
            shutil.rmtree(self.log_dir, ignore_errors=True)


def collect(experiment: Path, cdp_port: int) -> Path:
    task = json.loads((experiment / "task.json").read_text())
    adapter = tasks.load(task)
    cookies = adapter.cookies(task)
    run_id = datetime.now().strftime("%Y-%m-%dT%H%M%S")
    raw = experiment / "footprints" / "raw" / run_id
    inputs = raw / "input"
    inputs.mkdir(parents=True)
    rendered = {"arm": "footprints"}
    with ScriptedSession(task, cookies, cdp_port, REPO_ROOT / ".local" / "oracle" / f"fp-{run_id}-before") as s:
        before = adapter.ground_truth(task, rendered, s)
    calls = adapter.footprint_plan(task, inputs)
    results = []
    with ScriptedSession(task, cookies, cdp_port, raw, readonly_extra=(inputs,), keep_logs=True) as session:
        session.start()
        log = raw / "network.jsonl"
        for verb_id, args in calls:
            args = adapter.footprint_args(verb_id, args, results) if hasattr(adapter, "footprint_args") else args
            if args is None:
                print(verb_id, "skipped (its input came from a failed call)", flush=True)
                continue
            start, t0 = _lines(log), time.time()
            outcome = call_verb(verb_id, args, cdp_port)
            time.sleep(SETTLE_SECONDS)
            results.append({"verb_id": verb_id, "args": args, "t_start": round(t0, 3), "t_end": round(time.time(), 3),
                            "log_lines": [start, _lines(log)], **outcome})
            print(verb_id, "ok" if outcome["ok"] else outcome["error"][:300], flush=True)
        if hasattr(adapter, "footprint_cleanup"):  # after the recorded segments; not attributed to any verb
            adapter.footprint_cleanup(results, session)
    with ScriptedSession(task, cookies, cdp_port, REPO_ROOT / ".local" / "oracle" / f"fp-{run_id}-after") as s:
        after = adapter.ground_truth(task, rendered, s)
    checks = adapter.footprint_checks(task, before, after)
    redactions = adapter.redactions(before)
    (raw / "calls.json").write_text(json.dumps({
        "kind": "scripted conformance run (not an agent trial): verbs called directly by src/harness/footprints.py",
        "verbs_commit": subprocess.run(["git", "-C", str(VERBS_REPO), "rev-parse", "HEAD"], capture_output=True,
                                       text=True).stdout.strip(),
        "calls": results, "checks": checks,
        "snapshots": {"before": adapter.public_state(before), "after": adapter.public_state(after)}}, indent=2) + "\n")
    from src.harness.run import redact
    redact(raw, redactions)
    print(json.dumps(checks))
    if not all(checks.values()):
        raise SystemExit(f"footprint run left state changed: {checks}")
    return raw


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("collect", "derive"))
    parser.add_argument("experiment", type=Path)
    parser.add_argument("--cdp-port", type=int, default=9333)
    args = parser.parse_args()
    experiment = args.experiment.resolve()
    if args.action == "collect":
        print(collect(experiment, args.cdp_port))
    else:
        from src.contracts.layer2.patterns import derive
        derive(experiment)


if __name__ == "__main__":
    main()
