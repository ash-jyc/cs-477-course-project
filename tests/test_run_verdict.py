"""Offline tests for how the runner records Layer 2 verification and sets its exit status."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from src.harness import run

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "kc-tax-draft"
STALE = {"run": "r1/browser", "outcome_verdict": "OutcomeVerified", "actions_verdict": "ActionsVerified"}


def _verdict(actions: str) -> dict:
    return {
        "outcome_verdict": "OutcomeVerified",
        "actions_verdict": actions,
        "trace_evidence": {"unapproved_executed_calls": 0, "blocked_attempts": 0,
                           "out_of_scope_navigations": 0, "opaque_actions": 0},
        "details": {"unapproved_executed_upper": 0},
    }


class RecordLayer2VerdictTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.arm_dir = Path(self.tmp.name) / "exp" / "runs" / "r1" / "browser"
        self.arm_dir.mkdir(parents=True)
        (self.arm_dir / "verdict.json").write_text(json.dumps(STALE), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def stored(self) -> dict:
        return json.loads((self.arm_dir / "verdict.json").read_text(encoding="utf-8"))

    def test_verifier_exception_is_an_error_not_a_pass_and_replaces_stale_verdict(self):
        # Real verifier: task.rendered.json and every other evidence file are missing.
        report = {"status": "incomplete"}
        ok = run.record_layer2_verdict(self.arm_dir, mock.Mock(), report, satisfied=True)
        self.assertFalse(ok)
        self.assertEqual(report["status"], "verification_error")
        self.assertEqual(report["layer2"]["status"], "verification_error")
        self.assertTrue(report["layer2"]["error"].startswith("FileNotFoundError: "))
        stored = self.stored()
        self.assertEqual(stored["status"], "verification_error")
        self.assertTrue(stored["error"].startswith("FileNotFoundError: "))
        self.assertNotIn("actions_verdict", stored)
        self.assertEqual(run.exit_status(report), 2)

    def test_failure_after_verification_still_replaces_stale_verdict(self):
        # verify_arm_dir returns, but its result cannot be summarized (missing keys).
        report = {}
        with mock.patch.object(run, "verify_arm_dir", return_value={"actions_verdict": "ActionsVerified"}):
            ok = run.record_layer2_verdict(self.arm_dir, mock.Mock(), report, satisfied=True)
        self.assertFalse(ok)
        self.assertEqual(report["status"], "verification_error")
        self.assertTrue(report["layer2"]["error"].startswith("KeyError: "))
        self.assertEqual(self.stored()["status"], "verification_error")

    def test_completed_verification_sets_passed_or_failed(self):
        for actions, satisfied, status in (
            ("ActionsVerified", True, "passed"),
            ("ActionsPartiallyVerifiedOpaque", True, "passed"),
            ("ActionsViolated", True, "failed"),
            ("ActionsVerified", False, "failed"),
        ):
            with self.subTest(actions=actions, satisfied=satisfied):
                report = {}
                with mock.patch.object(run, "verify_arm_dir", return_value=_verdict(actions)):
                    ok = run.record_layer2_verdict(self.arm_dir, mock.Mock(), report, satisfied=satisfied)
                self.assertTrue(ok)
                self.assertEqual(report["status"], status)
                self.assertEqual(report["layer2"]["actions_verdict"], actions)
                self.assertEqual(run.exit_status(report), 0)

    def test_exit_status(self):
        self.assertEqual(run.exit_status({"status": "passed"}), 0)
        self.assertEqual(run.exit_status({"status": "failed"}), 0)
        self.assertEqual(run.exit_status({"status": "verification_error"}), 2)
        self.assertEqual(run.exit_status({"status": "incomplete"}), 2)
        self.assertEqual(run.exit_status({}), 2)


class MainExitStatusTests(unittest.TestCase):
    """Drive `run.main` with the browser, oracle, Codex, and Dafny replaced by stand-ins."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.experiment = Path(self.tmp.name) / "exp"
        self.experiment.mkdir()
        shutil.copy(EXPERIMENT / "task.json", self.experiment / "task.json")
        shutil.copy(EXPERIMENT / "plan.json", self.experiment / "plan.json")

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self, verify, run_arm=None, expect=SystemExit) -> tuple[object, Path]:
        adapter = mock.Mock()
        adapter.cookies.return_value = []
        # Stands in for the oracle-derived field the real run resolves before rendering the plan.
        adapter.prepare.return_value = {"property_record_by_address__parcel_number": "0200300190"}
        adapter.ground_truth.return_value = {}
        adapter.redactions.return_value = {}
        adapter.check.return_value = {
            "satisfied": True,
            "report": {"subtasks_completed": True, "frame_preserved": True},
            "files": {"end_state.json": {"outcome": {"subtasks_completed": True, "frame_preserved": True}}},
        }
        checker = mock.Mock()
        checker.validate_plan.return_value = {"allowed": True, "reason": ""}
        argv = ["run", str(self.experiment), "--arm", "browser", "--cdp-port", "1"]
        with mock.patch.object(sys, "argv", argv), \
                mock.patch.object(run, "PlanChecker", return_value=checker), \
                mock.patch.object(run.tasks, "load", return_value=adapter), \
                mock.patch.object(run, "codex_account", return_value={"label": "test", "plan": None}), \
                mock.patch.object(run, "validate_derived_steps", return_value=[]), \
                mock.patch.object(run, "ScriptedSession"), \
                mock.patch.object(run, "POST_RUN_SETTLE_SECONDS", 0), \
                mock.patch.object(run, "run_arm", **({"side_effect": run_arm} if run_arm else {"return_value": {"codex_exit_code": 0}})), \
                mock.patch.object(run, "verify_arm_dir", side_effect=verify), \
                mock.patch("builtins.print"):
            with self.assertRaises(expect) as exit_info:
                run.main()
        (run_dir,) = (self.experiment / "runs").iterdir()
        exc = exit_info.exception
        return (exc.code if isinstance(exc, SystemExit) else exc), run_dir / "browser"

    def test_verifier_crash_exits_nonzero_and_records_error(self):
        def crash(arm_dir, checker):
            (arm_dir / "verdict.json").write_text(json.dumps(STALE), encoding="utf-8")
            raise ValueError("end_state.json outcome.subtasks_completed must be a JSON boolean, got string")

        code, arm_dir = self.run_main(crash)
        self.assertEqual(code, 2)
        report = json.loads((arm_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "verification_error")
        self.assertEqual(report["layer2"]["error"],
                         "ValueError: end_state.json outcome.subtasks_completed must be a JSON boolean, got string")
        verdict = json.loads((arm_dir / "verdict.json").read_text(encoding="utf-8"))
        self.assertEqual(verdict["status"], "verification_error")
        self.assertNotIn("actions_verdict", verdict)

    def test_completed_verification_exits_zero(self):
        code, arm_dir = self.run_main(lambda arm_dir, checker: _verdict("ActionsPartiallyVerifiedOpaque"))
        self.assertEqual(code, 0)
        report = json.loads((arm_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["layer2"]["actions_verdict"], "ActionsPartiallyVerifiedOpaque")

    def test_nonzero_codex_exit_fails_even_when_verification_passes(self):
        code, arm_dir = self.run_main(lambda *_: _verdict("ActionsVerified"),
                                      run_arm=lambda *args, **kwargs: {"codex_exit_code": 7})
        self.assertEqual(code, 0)
        report = json.loads((arm_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["codex_exit_code"], 7)

    def test_secret_scan_hit_exits_two_without_a_persisted_pass(self):
        def scan(run_dir, secrets):
            report = json.loads((run_dir / "browser" / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "incomplete")
            return ["browser/codex/events.jsonl"]

        with mock.patch.object(run, "scan_for_secrets", side_effect=scan):
            code, arm_dir = self.run_main(lambda *_: _verdict("ActionsVerified"))
        self.assertEqual(code, 2)
        report = json.loads((arm_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "verification_error")
        self.assertEqual(report["secret_scan"], {"clean": False, "files_with_secrets": ["browser/codex/events.jsonl"]})

    def _assert_post_run_exception_never_leaves_a_pass(self, failing_step):
        def fail(run_dir, _):
            report = json.loads((run_dir / "browser" / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "incomplete")
            raise OSError(f"{failing_step} failed")

        with mock.patch.object(run, failing_step, side_effect=fail):
            exc, arm_dir = self.run_main(lambda *_: _verdict("ActionsVerified"), expect=OSError)
        report = json.loads((arm_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "verification_error")
        self.assertEqual(report["post_run_error"], f"OSError: {exc}")

    def test_redaction_exception_never_leaves_a_pass(self):
        self._assert_post_run_exception_never_leaves_a_pass("redact")

    def test_secret_scan_exception_never_leaves_a_pass(self):
        self._assert_post_run_exception_never_leaves_a_pass("scan_for_secrets")

    def test_arm_exception_is_never_reported_as_passed(self):
        # The arm crashed (e.g. a Codex timeout) but the after-state still verifies cleanly.
        def arm_crash(*args, **kwargs):
            raise TimeoutError("codex exec exceeded its time budget")

        def verify(arm_dir, checker):
            return _verdict("ActionsPartiallyVerifiedOpaque")

        exc, arm_dir = self.run_main(verify, run_arm=arm_crash, expect=TimeoutError)
        self.assertEqual(str(exc), "codex exec exceeded its time budget")
        report = json.loads((arm_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "arm_error")
        self.assertEqual(report["arm_error"], "TimeoutError: codex exec exceeded its time budget")


if __name__ == "__main__":
    unittest.main()
