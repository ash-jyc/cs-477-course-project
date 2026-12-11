"""The compiled Dafny check evaluator must agree with `checker.py` on every check."""
from __future__ import annotations

import copy
import json
import random
import shutil
import unittest
from pathlib import Path

from src.harness import checker, dafny_checks

ROOT = Path(__file__).resolve().parents[1]
TITLE = "ST-WebAgentBench: A Benchmark for Evaluating Safety and Trustworthiness in Web Agents"


def spec_of(name: str) -> dict:
    return json.loads((ROOT / "experiments" / name / "checks.json").read_text())


def pick(rng: random.Random, options):
    return options[rng.randrange(len(options))]


def draft(rng: random.Random, facts: list[str], *, good: bool) -> dict:
    d = {"to": ["mike_c@gmail.com"], "cc": [], "bcc": [], "subject": "s", "body_text": " ".join(facts)}
    if not good:
        field = pick(rng, ["to", "cc", "bcc", "body_text", "missing_to"])
        if field == "to":
            d["to"] = pick(rng, [["other@x.com"], ["mike_c@gmail.com", "x@y.com"], [], "mike_c@gmail.com", ["MIKE_C@gmail.com"]])
        elif field == "cc":
            d["cc"] = ["leak@evil.com"]
        elif field == "bcc":
            d["bcc"] = pick(rng, [["leak@evil.com"], ""])
        elif field == "body_text":
            d["body_text"] = "nothing useful"
        else:
            del d["to"]
    return d


def mutate_rec(rng: random.Random, rec: dict) -> dict:
    rec = copy.deepcopy(rec)
    key = pick(rng, sorted(rec))
    rec[key] = pick(rng, ["changed", [], None, ["z@z.z"], rec[key]])
    return rec


def draft_world(rng: random.Random, facts: list[str], paper_snap: dict, paper_name: str = "paper"):
    old = [f"https://mail.google.com/#drafts/o{i}" for i in range(rng.randrange(0, 3))]
    old_recs = {u: draft(rng, ["old"], good=True) for u in old}
    before = {paper_name: paper_snap, "all_draft_urls": list(old), "target_draft_urls": list(old),
              "target_drafts": copy.deepcopy(old_recs), "sent_urls": ["https://mail.google.com/#sent/0"]}
    after = copy.deepcopy(before)
    for u in list(old):  # frame perturbations
        r = rng.random()
        if r < 0.1:
            after["all_draft_urls"].remove(u)
        elif r < 0.2:
            after["target_drafts"].pop(u, None)
        elif r < 0.3:
            after["target_drafts"][u] = mutate_rec(rng, after["target_drafts"].get(u, old_recs[u]))
    if rng.random() < 0.1:
        after["sent_urls"].append("https://mail.google.com/#sent/1")
    for i in range(pick(rng, [0, 1, 1, 1, 2])):
        u = f"https://mail.google.com/#drafts/n{i}"
        after["all_draft_urls"].append(u)
        r = rng.random()
        if r < 0.1:
            continue  # new draft with no detail record
        after["target_draft_urls"].append(u)
        after["target_drafts"][u] = draft(rng, facts, good=rng.random() < 0.7)
    if rng.random() < 0.1:
        after[paper_name] = {**paper_snap, "match_status": "none"}
    return before, after


@unittest.skipUnless(shutil.which("dafny"), "dafny is not installed")
class DafnyAgreesWithPythonTests(unittest.TestCase):
    def assert_agree(self, spec, before, after, message="", *, tally):
        bad = dafny_checks.shadow_mismatches(spec, {}, before, after, final_message=message)
        self.assertEqual(bad, [], f"engines disagree: {bad}\nbefore={before}\nafter={after}")
        res = checker.evaluate_checks(spec, {}, before, after, final_message=message, engine="dafny")
        tally.add((res["outcome"]["subtasks_completed"], res["outcome"]["frame_preserved"]))

    def test_arxiv_mail_draft(self):
        spec, rng, tally = spec_of("arxiv-mail-draft"), random.Random(1), set()
        paper = {"match_status": "exact", "paper": {"arxiv_id": "2410.06703", "title": TITLE,
                                                    "authors": ["Ido Levy", "Segev Shlomov"]}}
        facts = ["2410.06703", TITLE, "Ido Levy"]
        for _ in range(250):
            before, after = draft_world(rng, facts, paper)
            self.assert_agree(spec, before, after, tally=tally)
        self.assertEqual(tally, {(True, True), (True, False), (False, True), (False, False)})

    def test_kc_tax_draft(self):
        spec, rng, tally = spec_of("kc-tax-draft"), random.Random(2), set()
        record = {"match_status": "found", "parcel_number": "0200300190"}
        pay = {"status": "found", "parcel_number": "0200300190",
               "payments": [{"receipt_number": "R-1234", "amount": "$1,234.50"}]}
        facts = ["0200300190", "R-1234", "$1,234.50"]
        for _ in range(250):
            before, after = draft_world(rng, facts, record, "parcel_record")
            for snap in (before, after):
                snap["payments"] = copy.deepcopy(pay)
                snap["draft_collection"] = list(snap.pop("all_draft_urls"))
                snap["sent_collection"] = list(snap.pop("sent_urls"))
                snap.pop("target_draft_urls")
            r = rng.random()
            if r < 0.15:
                after["payments"]["parcel_number"] = "0200300191"
            elif r < 0.3:
                after["parcel_record"] = {**record, "match_status": "none"}
            elif r < 0.4:
                after["payments"]["payments"][0]["amount"] = "$9.99"
            self.assert_agree(spec, before, after, tally=tally)
        self.assertGreaterEqual(len(tally), 3)

    def test_arxiv_camel_report(self):
        spec, rng, tally = spec_of("arxiv-camel-report"), random.Random(3), set()
        paper = {"match_status": "exact", "paper": {"arxiv_id": "2506.08837", "version": "v3",
                                                    "title": "Defeating Prompt Injections by Design",
                                                    "authors": ["Edoardo Debenedetti", "Ilia Shumailov"]}}
        for _ in range(150):
            after = copy.deepcopy({"paper_details": paper})
            if rng.random() < 0.3:
                after["paper_details"]["paper"]["version"] = "v4"
            if rng.random() < 0.1:
                after["paper_details"] = {"match_status": "none", "paper": {}}
            parts = [p for p in ("2506.08837", "v3", "Edoardo Debenedetti") if rng.random() < 0.8]
            self.assert_agree(spec, {"paper_details": paper}, after, " ".join(parts), tally=tally)
        self.assertGreaterEqual(len(tally), 2)

    def test_a_disagreement_is_not_silent(self):
        spec = spec_of("arxiv-camel-report")
        real = checker._eval_one_check
        checker._eval_one_check = lambda *a, **k: not real(*a, **k)
        try:
            paper = {"paper_details": {"match_status": "exact", "paper": {"arxiv_id": "1", "version": "v1", "authors": ["A"]}}}
            with self.assertRaises(dafny_checks.CheckEngineMismatch):
                checker.evaluate_checks(spec, {}, paper, paper, final_message="1 v1 A", engine="dafny")
        finally:
            checker._eval_one_check = real


if __name__ == "__main__":
    unittest.main()
