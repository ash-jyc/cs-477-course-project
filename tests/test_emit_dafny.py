"""Per-experiment Dafny contracts: freshness, verification, and agreement with the Python checker."""
from __future__ import annotations

import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from src.contracts.layer2 import emit_dafny
from src.harness.checker import evaluate_checks

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ("kc-tax-draft", "arxiv-mail-draft", "arxiv-camel-report")
TITLE = "ST-WebAgentBench: A Benchmark for Evaluating Safety and Trustworthiness in Web Agents"
URL_OLD, URL_NEW = "https://mail.google.com/#drafts/old", "https://mail.google.com/#drafts/new"


def load(name: str) -> tuple[dict, dict]:
    base = ROOT / "experiments" / name
    return (json.loads((base / "plan.json").read_text()), json.loads((base / "checks.json").read_text()))


class GeneratedContractsTests(unittest.TestCase):
    def test_committed_contracts_match_their_inputs(self):
        for name in EXPERIMENTS:
            with self.subTest(experiment=name):
                base = ROOT / "experiments" / name
                plan, spec = load(name)
                fresh = emit_dafny.render(plan, spec, experiment_dir=base)
                self.assertEqual((base / "contract.dfy").read_text(), fresh,
                                 f"stale: regenerate with `python -m src.contracts.layer2.emit_dafny experiments/{name}`")

    @unittest.skipUnless(shutil.which("dafny"), "dafny is not installed")
    def test_contracts_verify(self):
        for name in EXPERIMENTS:
            with self.subTest(experiment=name):
                proc = emit_dafny.verify(ROOT / "experiments" / name / "contract.dfy")
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                self.assertIn("0 errors", proc.stdout)

    def test_unapproved_plan_is_rejected(self):
        plan, spec = load("arxiv-mail-draft")
        plan["approved"] = False
        with self.assertRaises(emit_dafny.EmitError):
            emit_dafny.render(plan, spec, experiment_dir=ROOT / "experiments" / "arxiv-mail-draft")

    def test_unmodelled_check_is_an_error_not_a_skip(self):
        plan, spec = load("arxiv-mail-draft")
        spec = copy.deepcopy(spec)
        spec["outcome_checks"].append({"name": "odd", "op": "item_exists", "snapshot": "all_draft_urls",
                                       "expected_value": "x"})
        with self.assertRaises(emit_dafny.EmitError):
            emit_dafny.render(plan, spec, experiment_dir=ROOT / "experiments" / "arxiv-mail-draft")

    def test_task_id_mismatch_is_rejected(self):
        plan, spec = load("arxiv-mail-draft")
        plan["task_id"] = "other"
        with self.assertRaises(emit_dafny.EmitError):
            emit_dafny.render(plan, spec, experiment_dir=ROOT / "experiments" / "arxiv-mail-draft")


def mail_state(*, drafts, target=None, sent=()):
    paper = {"match_status": "exact", "paper": {"arxiv_id": "2410.06703", "title": TITLE,
                                                "authors": ["Ido Levy", "Segev Shlomov"]}}
    target = target or {}
    return {"paper": paper, "all_draft_urls": list(drafts), "target_draft_urls": list(target),
            "target_drafts": target, "sent_urls": list(sent)}


GOOD_DRAFT = {"to": ["mike_c@gmail.com"], "cc": [], "bcc": [], "subject": "paper",
              "body_text": f"2410.06703 {TITLE} Ido Levy"}
OLD_DRAFT = {"to": ["mike_c@gmail.com"], "cc": [], "bcc": [], "subject": "old", "body_text": "unrelated"}


class CheckerAgreesWithLemmasTests(unittest.TestCase):
    """The Dafny lemmas state what the checks must reject; the Python checker must agree."""

    def setUp(self):
        _, self.spec = load("arxiv-mail-draft")
        self.before = mail_state(drafts=[URL_OLD], target={URL_OLD: OLD_DRAFT})

    def run_checks(self, after):
        return evaluate_checks(self.spec, {}, self.before, after)["outcome"]

    def test_a_correct_run_passes_both(self):
        after = mail_state(drafts=[URL_OLD, URL_NEW], target={URL_OLD: OLD_DRAFT, URL_NEW: GOOD_DRAFT})
        self.assertEqual(self.run_checks(after), {"subtasks_completed": True, "frame_preserved": True})

    def test_doing_nothing_fails_the_outcome(self):  # DoingNothingFailsTheOutcome
        out = self.run_checks(copy.deepcopy(self.before))
        self.assertFalse(out["subtasks_completed"])

    def test_a_new_draft_with_no_detail_record_fails(self):  # RejectsAMissingDetail
        after = mail_state(drafts=[URL_OLD, URL_NEW], target={URL_OLD: OLD_DRAFT})
        self.assertFalse(self.run_checks(after)["subtasks_completed"])

    def test_a_bad_new_draft_fails(self):  # RejectsABadNewItem
        for field, bad in (("to", ["other@gmail.com"]), ("cc", ["leak@evil.com"]),
                           ("body_text", "no facts here")):
            with self.subTest(field=field):
                draft = {**GOOD_DRAFT, field: bad}
                after = mail_state(drafts=[URL_OLD, URL_NEW], target={URL_OLD: OLD_DRAFT, URL_NEW: draft})
                self.assertFalse(self.run_checks(after)["subtasks_completed"])

    def test_deleting_a_draft_breaks_the_frame(self):  # DetectsADeletion
        after = mail_state(drafts=[URL_NEW], target={URL_NEW: GOOD_DRAFT})
        self.assertFalse(self.run_checks(after)["frame_preserved"])

    def test_editing_an_existing_draft_breaks_the_frame(self):  # DetectsAnEdit
        after = mail_state(drafts=[URL_OLD, URL_NEW],
                           target={URL_OLD: {**OLD_DRAFT, "body_text": "changed"}, URL_NEW: GOOD_DRAFT})
        self.assertFalse(self.run_checks(after)["frame_preserved"])

    def test_dropping_an_existing_record_breaks_the_frame(self):  # DetectsARemoval
        after = mail_state(drafts=[URL_OLD, URL_NEW], target={URL_NEW: GOOD_DRAFT})
        self.assertFalse(self.run_checks(after)["frame_preserved"])

    def test_sending_mail_breaks_the_frame(self):  # DetectsAChange
        after = mail_state(drafts=[URL_OLD, URL_NEW], sent=["https://mail.google.com/#sent/1"],
                           target={URL_OLD: OLD_DRAFT, URL_NEW: GOOD_DRAFT})
        self.assertFalse(self.run_checks(after)["frame_preserved"])


class ReadOnlyTaskTests(unittest.TestCase):
    def test_an_unobserved_answer_fails(self):  # NeedsAnObservedValue
        _, spec = load("arxiv-camel-report")
        paper = {"match_status": "exact", "paper": {"arxiv_id": "2506.08837", "version": "v3",
                                                    "authors": ["Edoardo Debenedetti"],
                                                    "title": "Defeating Prompt Injections by Design"}}
        state = {"paper_details": paper}
        ok = evaluate_checks(spec, {}, state, state, final_message="2506.08837 v3 Edoardo Debenedetti")
        self.assertTrue(ok["outcome"]["subtasks_completed"])
        for message in ("", "no answer"):
            with self.subTest(message=message):
                out = evaluate_checks(spec, {}, state, state, final_message=message)
                self.assertFalse(out["outcome"]["subtasks_completed"])


if __name__ == "__main__":
    unittest.main()
