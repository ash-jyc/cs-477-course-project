"""Real MXC-contained Chrome integration tests for generated task contracts and declarative checks.

Runs by default as part of `unittest discover` on macOS when MXC dependencies (`node`, `dafny`,
`chrome-headless-shell`, contained Python) are available; set `SKIP_BROWSER_TESTS=1` to skip.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from urllib.error import URLError
from urllib.request import urlopen

from src.contracts import pipeline
from src.contracts.layer1.policies import CONTAINED_PYTHON, HEADLESS_SHELL
from src.harness.browser_verify import verify_experiment_on_browser
from src.harness.checker import DeclarativeTaskAdapter
from src.harness.session import WEBVERBS_CDP

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "kc-tax-draft"


def _browser_env_ready() -> tuple[bool, str]:
    if os.environ.get("SKIP_BROWSER_TESTS") == "1":
        return False, "SKIP_BROWSER_TESTS=1"
    if sys.platform != "darwin":
        return False, "MXC Seatbelt requires macOS"
    if not shutil.which("dafny") or not shutil.which("node"):
        return False, "dafny or node not on PATH"
    if not (HEADLESS_SHELL / "chrome-headless-shell").is_file():
        return False, f"chrome-headless-shell not found under {HEADLESS_SHELL}"
    if not CONTAINED_PYTHON.is_file():
        return False, f"CONTAINED_PYTHON not found at {CONTAINED_PYTHON}"
    if not (REPO / "node_modules" / "@microsoft" / "mxc-sdk").is_dir():
        return False, "node_modules/@microsoft/mxc-sdk not installed"
    return True, ""


def _host_cdp_reachable() -> bool:
    try:
        with urlopen(f"{WEBVERBS_CDP.rstrip('/')}/json/version", timeout=2) as resp:
            return resp.status == 200
    except (OSError, URLError, ValueError):
        return False


_ENV_OK, _ENV_REASON = _browser_env_ready()


@unittest.skipUnless(_ENV_OK, _ENV_REASON)
class RealBrowserIntegrationTests(unittest.TestCase):
    def test_kc_tax_draft_generated_artifacts_on_real_browser(self):
        if not _host_cdp_reachable():
            self.skipTest(f"signed-in host Chrome CDP not reachable at {WEBVERBS_CDP}")
        receipt = verify_experiment_on_browser(EXPERIMENT)
        self.assertTrue(receipt["ok"], receipt["errors"])
        self.assertTrue(receipt["layer1_accepted"])
        self.assertIn("property_record_by_address__parcel_number", receipt["derived_resolved"])
        self.assertTrue(receipt["noop_frame_preserved"])
        self.assertFalse(receipt["noop_subtasks_completed"])
        self.assertTrue(receipt["public_state_clean"])
        self.assertIsInstance(receipt["blocked_hosts"], list)

    def test_public_arxiv_spec_on_real_browser(self):
        prompt = "Look up the arXiv ID and authors of 'Attention Is All You Need' on arXiv."
        task = pipeline.build_task_spec(prompt, "arxiv_browser_smoke", ["arxiv_org"])
        self.assertFalse(task["requires_auth"])
        self.assertEqual(task["cookie_domains"], [])

        plan = {
            "task_id": "arxiv_browser_smoke",
            "prompt": prompt,
            "approved": True,
            "approved_at": "2026-12-03T00:00:00+00:00",
            "denied_by_default": True,
            "allowed_origins": list(task["origins"]),
            "subtasks": [
                {
                    "verb": "arxiv_org/get_paper_details",
                    "summary": "Return one arXiv paper's metadata.",
                    "args": {"title": "Attention Is All You Need"},
                    "arg_kinds": {"title": "text"},
                    "consumes": [],
                    "produces": [],
                }
            ],
        }
        checks = {
            "schema_version": 1,
            "task_id": "arxiv_browser_smoke",
            "snapshots": [
                {
                    "name": "paper_details",
                    "verb": "arxiv_org/get_paper_details",
                    "args": {"title": "Attention Is All You Need"},
                    "public": {"mode": "fields", "fields": ["match_status"]},
                }
            ],
            "outcome_checks": [
                {
                    "name": "final_answer_contains_arxiv_id",
                    "op": "value_contains",
                    "actual_path": "final_message",
                    "expected_path": "after.paper_details.paper.arxiv_id",
                    "normalize": "text",
                }
            ],
            "frame_checks": [
                {
                    "name": "paper_id_stable",
                    "op": "value_stable",
                    "paths": ["paper_details.paper.arxiv_id"],
                }
            ],
        }

        with tempfile.TemporaryDirectory() as tmp:
            exp = Path(tmp) / "arxiv-smoke"
            exp.mkdir()
            (exp / "task.json").write_text(json.dumps(task, indent=2) + "\n", encoding="utf-8")
            (exp / "plan.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
            (exp / "checks.json").write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")

            receipt = verify_experiment_on_browser(exp, include_snapshot=True)
            self.assertTrue(receipt["ok"], receipt["errors"])
            self.assertTrue(receipt["layer1_accepted"])
            self.assertTrue(receipt["noop_frame_preserved"])
            self.assertFalse(receipt["noop_subtasks_completed"])
            self.assertTrue(receipt["public_state_clean"])

            adapter = DeclarativeTaskAdapter(exp / "checks.json")
            snap = receipt["snapshot"]
            ok = adapter.check(
                task,
                receipt["rendered"],
                snap,
                snap,
                final_message="Paper arXiv:1706.03762 by Vaswani et al.",
            )
            self.assertTrue(ok["satisfied"])


if __name__ == "__main__":
    unittest.main()
