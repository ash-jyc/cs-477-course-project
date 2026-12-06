"""Trusted host oracle browser: runs scripted site lookups for before/after ground truth.

Used by `src/harness/run.py` on the host before and after an agent arm runs to:
  1. Resolve runtime-derived plan arguments (such as looking up a property's parcel number), and
  2. Snapshot independent before/after application state (`ground_truth`) for outcome and frame
     preservation verification.

Launches an isolated contained Chrome on first call using `src/harness/verb_call.py` and keeps all
temporary browser state under `.local/scripted-state/` (cleaned up on exit).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from contextlib import ExitStack
from pathlib import Path

from src.contracts.dafny import REPO_ROOT
from src.contracts.layer1.policies import VERBS_PYTHON, VERBS_REPO
from src.harness.launch import contained_browser

SETTLE_SECONDS = 4


def call_verb(verb_id: str, args: dict, cdp_port: int) -> dict:
    """Execute one verb directly against the contained Chrome at `cdp_port` (no MCP, no model)."""
    env = {
        "PATH": "/usr/bin:/bin",
        "HOME": os.environ["HOME"],
        "CHROME_DEBUG_PORT": str(cdp_port),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    proc = subprocess.run(
        [str(VERBS_PYTHON), str(REPO_ROOT / "src" / "harness" / "verb_call.py"), verb_id, json.dumps(args)],
        cwd=VERBS_REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    try:
        return json.loads(proc.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        return {"ok": False, "error": f"no result (exit {proc.returncode}): {proc.stderr[-500:]}"}


class ScriptedSession:
    """Contained Chrome context for host-side ground-truth snapshots and derived-field lookups."""

    def __init__(
        self,
        task: dict,
        cookies: list[dict],
        cdp_port: int,
        log_dir: Path,
        *,
        readonly_extra: tuple[Path, ...] = (),
        keep_logs: bool = False,
    ) -> None:
        self.task = task
        self.cookies = cookies
        self.cdp_port = cdp_port
        self.log_dir = log_dir
        self.readonly_extra = readonly_extra
        self.keep_logs = keep_logs
        self.state_dir = REPO_ROOT / ".local" / "scripted-state" / log_dir.name
        self.stack: ExitStack | None = None
        self.cdp_url: str | None = None

    def __enter__(self) -> "ScriptedSession":
        return self

    def start(self) -> str:
        if self.cdp_url is None:
            self.stack = ExitStack()
            self.cdp_url = self.stack.enter_context(
                contained_browser(
                    self.log_dir,
                    self.state_dir,
                    allowed_hosts=tuple(self.task["allowed_hosts"]),
                    cdp_port=self.cdp_port,
                    readonly_extra=self.readonly_extra,
                    cookies=self.cookies,
                )
            )
            time.sleep(SETTLE_SECONDS)
        return self.cdp_url

    def call(self, verb_id: str, args: dict) -> dict:
        self.start()
        return call_verb(verb_id, args, self.cdp_port)

    def page_title(self, url: str) -> str:
        from playwright.sync_api import sync_playwright

        cdp_url = self.start()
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
        shutil.rmtree(self.state_dir, ignore_errors=True)
        if not self.keep_logs:
            shutil.rmtree(self.log_dir, ignore_errors=True)
