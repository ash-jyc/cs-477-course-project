"""Offline tests for `src/harness/checker.py`, fail-closed `checks.json` validation, and `propose.py` helpers."""
from __future__ import annotations

import copy
import json
import shutil
import tempfile
import time
import unittest
from decimal import Decimal
from pathlib import Path

from src.contracts.layer2.propose import approve_plan, format_approval_summary, order_subtasks
from src.contracts.layer2.synthesize_checks import _wire_to_checks_spec
from src.harness.checker import (
    DeclarativeTaskAdapter,
    _contains_normalized,
    _eval_one_check,
    _normalize_for_match,
    build_public_state,
    evaluate_checks,
    validate_checks_spec,
)

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "kc-tax-draft"


def _contains(mode: str, expected: str, actual: str) -> bool:
    return _eval_one_check({"op": "value_contains", "actual_path": "after.body", "expected_value": expected,
                            "normalize": mode}, {}, {}, {"body": actual})


def _minimal_valid_spec(**overrides) -> dict:
    spec = {
        "schema_version": 1,
        "task_id": "sample_task",
        "snapshots": [
            {
                "name": "lists",
                "verb": "google_com/maps_google_com/list_saved_lists",
                "args": {},
                "public": {"mode": "raw"},
            }
        ],
        "outcome_checks": [
            {"name": "list_added", "op": "new_items_exist", "snapshot": "lists", "min_count": 1}
        ],
        "frame_checks": [
            {"name": "lists_kept", "op": "subset_preserved", "snapshot": "lists"}
        ],
    }
    spec.update(overrides)
    return spec


class ValidateChecksSpecTests(unittest.TestCase):
    def test_valid_spec_passes(self):
        validate_checks_spec(_minimal_valid_spec())

    def test_matcher_groups_validate_expected_sources(self):
        check = {"name": "facts", "op": "all_new_items_match", "collection_snapshot": "lists"}
        by_path = {"kind": "contains", "expected_path": "after.lists.0.fact", "normalize": "identifier"}
        by_value = {"kind": "contains", "value": "record"}
        for group, error in (
            ([by_path, by_value], None), ([], "must not be empty"),
            ([by_path, []], "invalid matcher"),
            ([{**by_path, "expected_path": "after.unknown.fact"}], "unknown snapshot"),
            ([{**by_path, "expected_path": ""}], "non-empty string"),
            ([{**by_path, "value": "record"}], "cannot specify both"),
            ([by_path, {**by_value, "normalize": "numeric"}], "was removed"),
        ):
            with self.subTest(group=group):
                spec = _minimal_valid_spec(outcome_checks=[{**check, "fields": {"body": group}}])
                if error:
                    with self.assertRaisesRegex(ValueError, error):
                        validate_checks_spec(spec)
                else:
                    validate_checks_spec(spec)

    def test_synthesis_preserves_repeated_matchers_and_singletons(self):
        raw = {"snapshots": [], "frame_checks": [], "outcome_checks": [{
            "name": "facts", "op": "all_new_items_match", "collection_snapshot": "lists",
            "detail_snapshot": "", "require_non_empty": True, "field_matchers": [
                {"field": "to", "kind": "equals_set_ci", "normalize": "text", "value_json": '["fixture"]',
                 "expected_path": ""},
                {"field": "body", "kind": "contains", "normalize": "identifier", "value_json": "",
                 "expected_path": "after.lists.0.fact"},
                {"field": "body", "kind": "contains", "normalize": "text", "value_json": '"record"',
                 "expected_path": ""},
            ],
        }]}
        spec = _wire_to_checks_spec(raw, {"task_id": "fixture", "prompt": "Read the fixture."}, {}, "fixture")
        self.assertEqual(spec["outcome_checks"][0]["fields"], {
            "to": {"kind": "equals_set_ci", "normalize": "text", "value": ["fixture"]},
            "body": [{"kind": "contains", "normalize": "identifier", "expected_path": "after.lists.0.fact"},
                     {"kind": "contains", "normalize": "text", "value": "record"}],
        })

    def test_rejects_mutating_and_malformed_snapshots(self):
        # 1. Non-zero/wrong schema version
        with self.assertRaisesRegex(ValueError, "schema_version"):
            validate_checks_spec(_minimal_valid_spec(schema_version=2))

        # 2. Mutating verb strictly forbidden in oracle snapshots
        bad_mut = _minimal_valid_spec(
            snapshots=[{"name": "w", "verb": "google_com/mail_google_com/create_draft", "args": {"to": ["a@b.com"], "subject": "s", "body": "b"}}]
        )
        with self.assertRaisesRegex(ValueError, "NOT read-only"):
            validate_checks_spec(bad_mut)

        # 3. Unknown verb
        with self.assertRaisesRegex(ValueError, "unknown verb"):
            validate_checks_spec(_minimal_valid_spec(snapshots=[{"name": "x", "verb": "nope/read", "args": {}}]))

        # 4. Unknown arg key
        with self.assertRaisesRegex(ValueError, "unknown args"):
            validate_checks_spec(
                _minimal_valid_spec(
                    snapshots=[{"name": "d", "verb": "google_com/mail_google_com/list_drafts", "args": {"bogus": 1}}]
                )
            )

        # 5. Missing required arg
        with self.assertRaisesRegex(ValueError, "missing required args"):
            validate_checks_spec(
                _minimal_valid_spec(
                    snapshots=[{"name": "s", "verb": "google_com/mail_google_com/search", "args": {}}]
                )
            )

        # 6. Forward `snap.*` reference
        with self.assertRaisesRegex(ValueError, "forward or unknown"):
            validate_checks_spec(
                _minimal_valid_spec(
                    snapshots=[
                        {"name": "p", "verb": "kingcounty_gov/recent_property_tax_payments", "args": {"parcel_number": "{snap.r.parcel_number}"}},
                        {"name": "r", "verb": "kingcounty_gov/property_record_by_address", "args": {"address": "8836 NE 150th St"}},
                    ]
                )
            )

        # 7. Bad `for_each` max_items / missing param
        with self.assertRaisesRegex(ValueError, "max_items"):
            validate_checks_spec(
                _minimal_valid_spec(
                    snapshots=[
                        {"name": "u", "verb": "google_com/mail_google_com/search", "args": {"query": "in:drafts"}},
                        {
                            "name": "d",
                            "verb": "google_com/mail_google_com/read_draft",
                            "args": {"draft_url": "{item}"},
                            "for_each": {"from": "u", "param": "draft_url", "max_items": 201},
                        },
                    ]
                )
            )

        # 8. Bad extract.replace
        with self.assertRaisesRegex(ValueError, "extract.replace"):
            validate_checks_spec(
                _minimal_valid_spec(
                    snapshots=[
                        {
                            "name": "lists",
                            "verb": "google_com/maps_google_com/list_saved_lists",
                            "args": {},
                            "extract": {"kind": "list_field", "list_path": "list_names", "replace": ["only-one"]},
                        }
                    ]
                )
            )

    def test_rejects_bad_checks_and_redactions(self):
        # Empty outcome_checks / frame_checks
        with self.assertRaisesRegex(ValueError, "outcome_checks"):
            validate_checks_spec(_minimal_valid_spec(outcome_checks=[]))
        with self.assertRaisesRegex(ValueError, "frame_checks"):
            validate_checks_spec(_minimal_valid_spec(frame_checks=[]))

        # Frame op inside outcome_checks or vice versa
        with self.assertRaisesRegex(ValueError, "not allowed in outcome_checks"):
            validate_checks_spec(
                _minimal_valid_spec(outcome_checks=[{"name": "bad", "op": "subset_preserved", "snapshot": "lists"}])
            )
        with self.assertRaisesRegex(ValueError, "not allowed in frame_checks"):
            validate_checks_spec(
                _minimal_valid_spec(frame_checks=[{"name": "bad", "op": "new_items_exist", "snapshot": "lists"}])
            )

        # Bad redaction URL
        with self.assertRaisesRegex(ValueError, "invalid http"):
            validate_checks_spec(
                _minimal_valid_spec(
                    redactions=[{"kind": "email_from_page_title", "url": "javascript:alert(1)", "replacement": "<x>"}]
                )
            )

        # for_each arg must reference {item}
        with self.assertRaisesRegex(ValueError, "\\{item\\}"):
            validate_checks_spec(
                _minimal_valid_spec(
                    snapshots=[
                        {"name": "u", "verb": "google_com/mail_google_com/search", "args": {"query": "in:drafts"}},
                        {
                            "name": "d",
                            "verb": "google_com/mail_google_com/read_draft",
                            "args": {"draft_url": "https://mail.google.com/mail/u/0/#drafts/static"},
                            "for_each": {"from": "u", "param": "draft_url"},
                        },
                    ]
                )
            )

        # existing_items_unchanged rejects empty fields list []
        with self.assertRaisesRegex(ValueError, "non-empty list"):
            validate_checks_spec(
                _minimal_valid_spec(
                    frame_checks=[{"name": "bad", "op": "existing_items_unchanged", "snapshot": "lists", "fields": []}]
                )
            )

        # all_new_items_match rejects empty string/list matcher values
        with self.assertRaisesRegex(ValueError, "non-empty"):
            validate_checks_spec(
                _minimal_valid_spec(
                    outcome_checks=[
                        {
                            "name": "bad_matcher",
                            "op": "all_new_items_match",
                            "collection_snapshot": "lists",
                            "fields": {"to": {"kind": "equals_set_ci", "value": [""]}},
                        }
                    ]
                )
            )

        # tasks.load rejects checks.json with mismatched task_id
        from src.harness import tasks as task_loader

        with tempfile.TemporaryDirectory() as tmp:
            exp = Path(tmp)
            (exp / "checks.json").write_text(json.dumps(_minimal_valid_spec(task_id="other_id")), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "does not match task.json"):
                task_loader.load(exp, {"task_id": "expected_id"})


class DeclarativeOperatorsAndAdapterTests(unittest.TestCase):
    def test_scalar_comparisons_reject_containers_and_nonfinite_values(self):
        for actual in ({"body": "5"}, ["5"], ("5",), {"5"}, True, float("nan"), float("inf"), Decimal("NaN")):
            for mode in ("text", "amount", "identifier", "exact"):
                with self.subTest(actual=actual, mode=mode):
                    self.assertEqual(_normalize_for_match(actual, mode), "")
                    for check in (
                        {"op": "all_new_items_match", "collection_snapshot": "items",
                         "fields": {"body": {"kind": "contains", "value": "5", "normalize": mode}}},
                        {"op": "any_new_item_contains", "collection_snapshot": "items", "field": "body",
                         "expected_value": "5", "normalize": mode},
                        {"op": "item_exists", "snapshot": "items", "field": "body", "match": "equals_ci",
                         "expected_path": "after.body", "normalize": mode},
                        {"op": "value_contains", "actual_path": "after.body", "expected_value": "5", "normalize": mode},
                        {"op": "value_equals", "actual_path": "after.body", "expected_path": "after.body", "normalize": mode},
                    ):
                        self.assertFalse(_eval_one_check(check, {}, {"items": []}, {"body": actual, "items": [{"body": actual}]}))
        equal = {"op": "value_equals", "actual_path": "after.body", "expected_path": "before.body"}
        self.assertTrue(_eval_one_check(equal, {}, {"body": None}, {"body": None}))
        self.assertFalse(_eval_one_check(equal, {}, {}, {}))
        self.assertEqual(_normalize_for_match("Cafe\u0301", "exact"), "Café")

    def test_all_ten_operators_and_privacy_projection(self):
        spec = {
            "schema_version": 1,
            "task_id": "op_matrix",
            "snapshots": [
                {"name": "items", "verb": "google_com/maps_google_com/list_locations", "args": {"list_name": "Trip"}, "public": {"mode": "raw"}},
                {"name": "details", "verb": "google_com/mail_google_com/read_draft", "args": {"draft_url": "{item}"}, "for_each": {"from": "items", "param": "draft_url"}, "public": {"mode": "hash_map", "fields": ["to", "body_text"]}},
                {"name": "immutable", "verb": "google_com/maps_google_com/list_saved_lists", "args": {}, "public": {"mode": "fields", "fields": ["list_names"]}},
                {"name": "sensitive_auto", "verb": "google_com/mail_google_com/search", "args": {"query": "x"}},
                {"name": "lookup", "verb": "arxiv_org/get_paper_details", "args": {"title": "Attention"}, "public": {"mode": "omit"}},
            ],
            "outcome_checks": [
                {"name": "added", "op": "new_items_exist", "snapshot": "items", "min_count": 1},
                {
                    "name": "matched",
                    "op": "all_new_items_match",
                    "collection_snapshot": "items",
                    "detail_snapshot": "details",
                    "require_non_empty": True,
                    "fields": {
                        "to": {"kind": "equals_set_ci", "value": ["a@example.com"]},
                        "cc": {"kind": "empty"},
                        "tag": {"kind": "equals_ci", "value": "TAX"},
                    },
                },
                {
                    "name": "has_amount",
                    "op": "any_new_item_contains",
                    "collection_snapshot": "items",
                    "detail_snapshot": "details",
                    "field": "body_text",
                    "expected_path": "after.lookup.paper.amount",
                    "normalize": "amount",
                },
                {"name": "item_found", "op": "item_exists", "snapshot": "items", "expected_value": "id2", "match": "equals_ci"},
                {"name": "val_eq", "op": "value_equals", "actual_path": "after.lookup.match_status", "expected_value": "exact", "normalize": "exact"},
                {"name": "msg_has", "op": "value_contains", "actual_path": "final_message", "expected_path": "after.lookup.paper.arxiv_id", "normalize": "identifier"},
            ],
            "frame_checks": [
                {"name": "kept", "op": "subset_preserved", "snapshot": "items"},
                {"name": "old_unchanged", "op": "existing_items_unchanged", "snapshot": "details", "fields": ["to", "body_text"]},
                {"name": "immutable_same", "op": "collection_unchanged", "snapshot": "immutable"},
                {"name": "stable", "op": "value_stable", "paths": ["lookup.paper.arxiv_id"]},
            ],
        }
        before = {
            "items": ["id1"],
            "details": {"id1": {"to": ["a@example.com"], "cc": [], "tag": "tax", "body_text": "Keep me"}},
            "immutable": {"list_names": ["Favorites"]},
            "sensitive_auto": {"messages": [{"snippet": "secret text"}]},
            "lookup": {"match_status": "exact", "paper": {"arxiv_id": "1706-03762", "amount": "$1,250.50"}},
        }
        after = copy.deepcopy(before)
        after["items"].append("id2")
        after["details"]["id2"] = {"to": ["A@example.com"], "cc": [], "tag": "Tax", "body_text": "Paid 1250.50"}

        ok = evaluate_checks(spec, {}, before, after, final_message="Verified ID 170603762")
        self.assertTrue(ok["satisfied"])
        pub_after = ok["files"]["end_state.json"]["after"]
        self.assertNotIn("lookup", pub_after)  # mode="omit"
        self.assertIn("sensitive_auto_sha256", pub_after)  # auto-hashed because "messages" is sensitive
        self.assertNotIn("secret text", json.dumps(pub_after))
        self.assertNotIn("Paid 1250.50", json.dumps(pub_after))

        # Missing detail key (rogue item outside filter) must fail all_new_items_match.
        rogue = copy.deepcopy(after)
        rogue["items"].append("id3")
        self.assertFalse(evaluate_checks(spec, {}, before, rogue, final_message="1706.03762")["outcome"]["subtasks_completed"])

        # Empty expected value must never vacuously pass value_contains / any_new_item_contains.
        empty_exp = copy.deepcopy(after)
        empty_exp["lookup"]["paper"]["amount"] = ""
        self.assertFalse(evaluate_checks(spec, {}, before, empty_exp, final_message="170603762")["outcome"]["subtasks_completed"])

        # Missing final_message content fails value_contains.
        self.assertFalse(evaluate_checks(spec, {}, before, after, final_message="Done")["outcome"]["subtasks_completed"])

        # Mutated immutable collection fails collection_unchanged.
        bad_frame = copy.deepcopy(after)
        bad_frame["immutable"]["list_names"].append("Extra")
        self.assertFalse(evaluate_checks(spec, {}, before, bad_frame, final_message="170603762")["outcome"]["frame_preserved"])

        # Typo / missing field in existing_items_unchanged.fields fails closed instead of hashing None==None.
        bad_field_spec = copy.deepcopy(spec)
        bad_field_spec["frame_checks"][1]["fields"] = ["to", "nonexistent_field"]
        self.assertFalse(evaluate_checks(bad_field_spec, {}, before, after, final_message="170603762")["outcome"]["frame_preserved"])

        # None must never spuriously equal "" under text/amount/identifier normalization in value_equals.
        none_eq_spec = copy.deepcopy(spec)
        none_eq_spec["outcome_checks"] = [
            {"name": "none_vs_empty", "op": "value_equals", "actual_path": "after.lookup.match_status", "expected_value": "", "normalize": "text"}
        ]
        none_after = copy.deepcopy(after)
        none_after["lookup"]["match_status"] = None
        self.assertFalse(evaluate_checks(none_eq_spec, {}, before, none_after)["outcome"]["subtasks_completed"])

    def test_amount_contains_respects_number_boundaries(self):
        def contains(expected: str, actual: str) -> bool:
            return _contains("amount", expected, actual)

        self.assertFalse(contains("$500", "Paid $1,500"))
        self.assertFalse(contains("$500", "Paid $500.75"))
        self.assertTrue(contains("$500", "Paid $500."))
        self.assertTrue(contains("$1,250.50", "Paid 1250.50"))
        # Space-separated tokens are never merged into one amount.
        self.assertFalse(contains("12500", "12 500"))
        # Signs and decimal points are part of the number.
        self.assertFalse(contains("5", "-5"))
        self.assertFalse(contains("5", "x -5"))
        self.assertTrue(contains("-5", "x -5"))
        self.assertTrue(contains("-5", "owed -$5"))
        self.assertFalse(contains("5", "0.5"))
        self.assertFalse(contains("1234.5", "1234.51"))
        # Equal values match across trailing fractional zeros and thousands separators.
        self.assertTrue(contains("1234.5", "1,234.50"))
        self.assertTrue(contains("6003.3", "Paid $6,003.30"))
        # Hyphens are never joined: digits on both sides of a hyphen form a compound (a date, range,
        # difference, or ID) that is neither one amount nor several. A numeral hyphenated onto a
        # word ("A-5") is part of that word.
        self.assertFalse(contains("105", "balance 10-5"))
        self.assertFalse(contains("10", "balance 10-5"))
        self.assertFalse(contains("5", "balance 10-5"))
        self.assertFalse(contains("-5", "balance 10-5"))
        self.assertFalse(contains("20261203", "2026-12-03"))
        self.assertFalse(contains("12", "paid 2026-12-03"))
        self.assertFalse(contains("35", "3-5"))
        self.assertFalse(contains("5", "Unit A-5"))
        self.assertFalse(contains("-5", "Unit A-5"))
        # An amount next to a date still matches; the date contributes no amount.
        self.assertTrue(contains("$6,003.30", "Paid $6,003.30 on 2026-04-30"))
        # A hyphenated parcel number is not an amount, and a zero-padded integer is a code.
        self.assertFalse(contains("0200300190", "Parcel 020030-0190"))
        self.assertFalse(contains("200300190", "Parcel 0200300190"))
        self.assertFalse(contains("5", "05"))
        # Normalization only composes, lowercases, and collapses whitespace; the tokenizer reads numbers.
        self.assertEqual(_normalize_for_match("Paid  $1,234,567.89\n", "amount"), "paid $1,234,567.89")
        self.assertEqual(_normalize_for_match("5\N{NO-BREAK SPACE}KG", "amount"), "5 kg")
        self.assertEqual(_normalize_for_match("\N{MINUS SIGN}5", "amount"), "\N{MINUS SIGN}5")
        self.assertEqual(_normalize_for_match("Cafe\N{COMBINING ACUTE ACCENT}", "amount"), "caf\N{LATIN SMALL LETTER E WITH ACUTE}")
        self.assertEqual(_normalize_for_match(None, "amount"), "")
        # Text mode keeps plain substring semantics.
        self.assertTrue(_contains_normalized("500", "paid 1500", "text"))
        self.assertFalse(contains("", "paid 500"))

        # The same boundaries apply through every contains operator.
        spec = _minimal_valid_spec(outcome_checks=[
            {"name": "msg_has", "op": "value_contains", "actual_path": "final_message", "expected_value": "$500", "normalize": "amount"},
        ])
        snap = {"lists": ["Favorites"]}
        for message, ok in (("Paid $1,500", False), ("Paid $500.75", False), ("Paid $500 on time", True),
                            ("Paid 2026-05-00 on time", False)):
            got = evaluate_checks(spec, {}, snap, snap, final_message=message)["outcome"]["subtasks_completed"]
            self.assertEqual(got, ok, message)

    def test_amount_sign_currency_and_local_boundaries(self):
        cases = [
            ("-5", "Owed -$5", True), ("-5", "Paid − $5", True), ("$5", "Paid − $5", False),
            ("-5", "﹣5", True), ("-5", "－5", True), ("-5", "--5", False), ("-5", "+-5", False),
            ("5", "+5", True), ("0", "-0.00", True), ("5", "05", False), ("5", "05e0", False),
            ("6.5", "06.50", True), ("$5", "$05e0", True), ("5000", "5e+3", True),
            ("0.005", "5E-3", True), ("0.5", ".5", True), ("0.5", "no.5", False),
            ("5", "5e12345", False), ("5", "5e00000", False), ("5", "5\u200b0", False),
            ("1.2", "1.2.3", False), ("1", "1,23,456", False), ("456", "1,23,456", False),
            ("6775.27", "6.775,27", False), ("5", "$5–$10", False), ("5", "5/6", False),
            ("10", "10:30", False), ("5", "A5", False), ("5", "5kg", False), ("5", "5th", False),
            ("5", "5 °C", False), ("5", "5 ‰", False), ("5", "5 %", False), ("5%", "5 %", True),
            ("5%", "5%2", False), ("5%", "5", False), ("$5", "US$5", True), ("$5", "C$5", False),
            ("$5", "€ 5", False), ("$5", "5 €", False), ("€5", "5€", True), ("$5", "$ 5", True),
            ("792964", "see https://example.invalid/items/792964", False),
            ("792964", "contact 792964@example.invalid", False),
        ]
        for expected, actual, want in cases:
            with self.subTest(expected=expected, actual=actual):
                self.assertEqual(_contains("amount", expected, actual), want)

    def test_natural_tax_draft_amount_formats(self):
        for body in (
            "Paid $6,775.27 10/28/2026", "Paid 6775.27 to King County.", "Amount - $6,775.27",
            "792964 - $6,775.27", "$6,775.27 USD", "6775.27 dollars", "Amount paid:$6,775.27",
            "amount:6775.27", "Paid ($6,775.27 on Oct 28)", "Paid $6,775.27-thank you",
        ):
            with self.subTest(body=body):
                self.assertTrue(_contains("amount", "$6,775.27", body))
        for body in ("Debit (6,775.27)", "($6,775.27)", "Paid $6,775.27kg", "Paid 6 775.27"):
            with self.subTest(body=body):
                self.assertFalse(_contains("amount", "$6,775.27", body))

    def test_amount_value_equals_compares_single_numbers_as_quantities(self):
        def equals(expected: str, actual: str, op: str = "value_equals") -> bool:
            check = {"op": op, "actual_path": "after.amount", "expected_value": expected, "normalize": "amount"}
            return _eval_one_check(check, {}, {}, {"amount": actual})

        self.assertTrue(equals("1234.5", "1,234.50"))
        self.assertTrue(equals("1234.5", "1,234.50", "value_contains"))
        self.assertTrue(equals("$5", "5"))
        self.assertTrue(equals("$5", "$ 5"))
        self.assertTrue(equals("$5", "$5.00"))
        self.assertFalse(equals("$5", "\N{EURO SIGN}5"))
        self.assertFalse(equals("$5", "\N{EURO SIGN} 5"))
        self.assertFalse(equals("5", "5%"))
        self.assertTrue(equals("5000", "5e3"))
        self.assertFalse(equals("5", "-5"))
        self.assertFalse(equals("5", "(5)"))
        # Leading zeros: a bare zero-padded integer is a code; a marked or decimal amount is a quantity.
        self.assertFalse(equals("05", "5"))
        self.assertFalse(equals("5", "05e0"))
        self.assertTrue(equals("$06.50", "6.50"))
        self.assertTrue(equals("6.50", "$06.50"))
        # Exact at any precision: no rounding to a decimal context.
        tiny = "-1." + "0" * 28
        self.assertFalse(equals(tiny + "1", tiny + "2"))
        self.assertFalse(equals(tiny + "1", tiny + "2", "value_contains"))
        self.assertTrue(equals(tiny + "1", tiny + "10"))
        self.assertFalse(equals("1" + "0" * 40, "1" + "0" * 39 + "1"))
        self.assertTrue(equals("1" + "0" * 40, "1e40"))
        self.assertFalse(equals("0.1", "0.10000000000000000000000000001"))
        # A compound is never a single amount: no hyphen is joined for equality either.
        self.assertFalse(equals("105", "10-5"))
        self.assertFalse(equals("20261203", "2026-12-03"))
        self.assertFalse(equals("0200300190", "020030-0190"))
        self.assertFalse(equals("0200300190", "200300190"))
        # Identical text is still equal even when it is not a number.
        self.assertFalse(equals("1.2.3", "1.2"))
        self.assertTrue(equals("1.2.3", "1.2.3"))

        # Field matchers and item_exists share the same amount equality.
        spec = _minimal_valid_spec(outcome_checks=[
            {"name": "amount_listed", "op": "item_exists", "snapshot": "lists", "expected_value": "1234.5",
             "match": "equals", "normalize": "amount"},
        ])
        for items, ok in ((["$1,234.50"], True), (["1234.51"], False), (["1,234.50%"], False), (["1-234.5"], False)):
            snap = {"lists": items}
            self.assertEqual(evaluate_checks(spec, {}, snap, snap)["outcome"]["subtasks_completed"], ok, items)
        matcher_spec = _minimal_valid_spec(outcome_checks=[
            {"name": "new_amount", "op": "all_new_items_match", "collection_snapshot": "lists",
             "fields": {"amount": {"kind": "equals", "value": "$6,775.27", "normalize": "amount"}}},
        ])
        for amount, ok in (("6775.27", True), ("$6,775.270", True), ("$ 6,775.27", True), ("6775-27", False),
                           ("\N{EURO SIGN}6775.27", False), ("\N{EURO SIGN} 6775.27", False), ("($6,775.27)", False)):
            got = evaluate_checks(matcher_spec, {}, {"lists": []}, {"lists": [{"amount": amount}]})
            self.assertEqual(got["outcome"]["subtasks_completed"], ok, amount)
        set_spec = _minimal_valid_spec(outcome_checks=[
            {"name": "new_amounts", "op": "all_new_items_match", "collection_snapshot": "lists",
             "fields": {"amounts": {"kind": "equals_set_ci", "value": ["$5", "6,775.27"], "normalize": "amount"}}},
        ])
        for amounts, ok in ((["6775.27", "5.00"], True), (["6775.27"], False), (["6775.27", "5", "7"], False),
                            (["6775.27", "\N{EURO SIGN}5"], False), (["6775.27", "-5"], False)):
            got = evaluate_checks(set_spec, {}, {"lists": []}, {"lists": [{"amounts": amounts}]})
            self.assertEqual(got["outcome"]["subtasks_completed"], ok, amounts)

    def test_identifier_matches_exact_digit_strings_on_token_boundaries(self):
        def contains(expected: str, actual: str) -> bool:
            return _contains("identifier", expected, actual)

        cases = [
            # One hyphen between digits is joined; leading zeros are significant.
            ("0200300190", "Parcel 020030-0190", True),
            ("0200300190", "Parcel 020030-0190.", True),
            ("020030-0190", "Parcel 0200300190", True),
            ("0200300190", "Parcel 020030\N{NON-BREAKING HYPHEN}0190", True),
            ("0200300190", "Parcel 020030\N{HYPHEN}0190", True),
            ("200300190", "Parcel 020030-0190", False),
            ("0190", "Parcel 020030-0190", False),
            ("1706-03762", "Verified ID 170603762", True),
            # Whole tokens only: no fragment of a longer digit run or word.
            ("792964", "1792964", False),
            ("792964", "792964.00", False),
            ("500", "1500", False),
            ("500", "5001", False),
            ("5", "A5", False),
            ("5", "5th", False),
            ("0200300190", "0200300190a", False),
            ("R991", "latest receipt R991 amount", True),
            ("R991", "receipt XR991", False),
            ("KC-12345", "ref KC-12345.", True),
            # Spaces, dots, commas, en dashes, and minus signs are never joined.
            ("12500", "12 500", False),
            ("0200300190", "0200 300 190", False),
            ("792964", "0200300190 792964 $6,775.27", True),
            ("0200300190", "0200300190 792964 $6,775.27", True),
            ("0200300190", "020030\N{EN DASH}0190", False),
            ("105", "10\N{MINUS SIGN}5", False),
            ("170603762", "arXiv 1706.03762", False),
            # A decimal or grouping separator, a sign, or a hyphenated prefix/suffix belongs to the token.
            ("1", "1.0", False),
            ("1", "x .1", False),
            ("12", "12,345", False),
            ("345", "12,345", False),
            ("12345", "-12345", False),
            ("12345", "+12345", False),
            ("12345", "\N{MINUS SIGN}12345", False),
            ("12345", "KC-12345", False),
            ("12345", "12345-A", False),
            ("12345", "receipt: 12345-", False),
            ("12345", "$12345", False),
            ("12345", "id=12345", True),
            ("0200300190", "Parcel ID = 020030-0190", True),
            ("0200300190", "Parcel:020030-0190", True),
            ("792964", "Receipt:792964", True),
            ("792964", "Receipt No.:792964", True),
            ("792964", "Receipt #792964", True),
            ("12345", "12345/6", False),
            ("5", "no.5", False),
            # Ordinary punctuation is a boundary.
            ("12345", "Receipt #12345.", True),
            ("12345", "Receipt \N{NUMERO SIGN}12345", True),
            ("12345", "receipt 12345, paid", True),
            ("12345", "(12345)", True),
            ("12345", "\"12345\"", True),
            ("12345", "**12345**", True),
            ("12345", "| 12345 | $6,775.27 |", True),
            ("12345", "|12345|$6,775.27|", True),
            ("12345", "APN | `12345`", True),
            ("792964", "County:\N{BULLET} October 28, 2026 \N{EM DASH} $6,775.27 (receipt 792964)\N{BULLET} April 27", True),
            ("722776", "\N{BULLET}722776\N{BULLET}", True),
            ("12345", "Receipt 12345: $6,775.27", True),
            ("12345", "Receipt 12345 $6,775.27", True),
            ("12345", "Parcel - 12345", True),
        ]
        for expected, actual, want in cases:
            with self.subTest(expected=expected, actual=actual):
                self.assertEqual(contains(expected, actual), want)
        self.assertEqual(_normalize_for_match("Parcel  020030-0190", "identifier"), "parcel 020030-0190")
        self.assertFalse(contains("", "0200300190"))

    def test_identifier_rejects_compounds_fragments_and_references(self):
        """Wrong values that earlier matchers accepted; each expectation is written out literally."""
        cases = [
            # At most one hyphen is joined; a longer hyphenated run only equals itself.
            ("20261203", "Date 2026-12-03", False),
            ("12", "Date 2026-12-03", False),
            ("03", "Date 2026-12-03", False),
            ("1234", "12-3-4", False),
            ("2026-12-03", "Date 2026-12-03.", True),
            # An en or em dash makes the digit run part of a compound; no fragment matches.
            ("0190", "020030\N{EN DASH}0190", False),
            ("020030", "020030\N{EN DASH}0190", False),
            ("12345", "KC\N{EN DASH}12345", False),
            ("12345", "12345\N{EN DASH}A", False),
            ("12345", "KC\N{EM DASH}12345", False),
            ("12345", "12345\N{EM DASH}A", False),
            # A combining mark continues the token.
            ("12345", "Receipt-like 12345\N{COMBINING ACUTE ACCENT}x", False),
            ("12345", "12345\N{COMBINING ACUTE ACCENT}", False),
            ("12345", "12345\N{ZERO WIDTH SPACE}6", False),
            # A number inside a URL path, a query parameter, or an email address is not evidence.
            ("792964", "More at https://example.invalid/items/792964", False),
            ("792964", "More at https://example.invalid/items?page=792964", False),
            ("792964", "More at www.example.invalid/792964", False),
            ("792964", "More at example.invalid/items/792964", False),
            ("792964", "Contact 792964@example.invalid", False),
            ("792964", "Contact mail.792964@example.invalid", False),
            ("792964", "Receipt 792964 (see https://example.invalid/items/1)", True),
        ]
        for expected, actual, want in cases:
            with self.subTest(expected=expected, actual=actual):
                self.assertEqual(_contains("identifier", expected, actual), want)

    def test_identifier_equality_never_computes_a_value(self):
        def equals(expected: str, actual: str, op: str = "value_equals") -> bool:
            check = {"op": op, "actual_path": "after.id", "expected_value": expected, "normalize": "identifier"}
            return _eval_one_check(check, {}, {}, {"id": actual})

        self.assertTrue(equals("0200300190", "020030-0190"))
        self.assertTrue(equals("0200300190", " 0200300190 "))
        self.assertFalse(equals("0200300190", "200300190"))
        self.assertFalse(equals("1234", "12-3-4"))
        self.assertFalse(equals("20261203", "2026-12-03"))
        self.assertTrue(equals("2026-12-03", "2026-12-03"))
        self.assertFalse(equals("0200300190", "020030\N{EN DASH}0190"))
        self.assertFalse(equals("1.0", "1"))
        self.assertFalse(equals("1", "1.0"))
        self.assertFalse(equals("5", "+5"))
        self.assertFalse(equals("1,234", "1234"))
        self.assertTrue(equals("R991", "r991"))
        self.assertFalse(equals("1", "1.0", "value_contains"))
        self.assertTrue(equals("0200300190", "Parcel 020030-0190", "value_contains"))
        self.assertFalse(equals("200300190", "Parcel 020030-0190", "value_contains"))

        # Field matchers and item_exists share identifier equality.
        spec = _minimal_valid_spec(outcome_checks=[
            {"name": "parcel_listed", "op": "item_exists", "snapshot": "lists", "expected_value": "0200300190",
             "match": "equals", "normalize": "identifier"},
        ])
        for items, ok in ((["020030-0190"], True), (["200300190"], False), (["0200300190.0"], False)):
            snap = {"lists": items}
            self.assertEqual(evaluate_checks(spec, {}, snap, snap)["outcome"]["subtasks_completed"], ok, items)
        contains_spec = _minimal_valid_spec(outcome_checks=[
            {"name": "parcel_mentioned", "op": "item_exists", "snapshot": "lists", "expected_value": "0200300190",
             "match": "contains", "normalize": "identifier"},
        ])
        for items, ok in ((["Parcel 020030-0190"], True), (["Parcel 10200300190"], False)):
            snap = {"lists": items}
            self.assertEqual(evaluate_checks(contains_spec, {}, snap, snap)["outcome"]["subtasks_completed"], ok, items)
        matcher_spec = _minimal_valid_spec(outcome_checks=[
            {"name": "new_parcel", "op": "all_new_items_match", "collection_snapshot": "lists",
             "fields": {"parcel": {"kind": "equals_ci", "value": "020030-0190", "normalize": "identifier"}}},
        ])
        for parcel, ok in (("0200300190", True), ("200300190", False), ("0200300190.0", False)):
            got = evaluate_checks(matcher_spec, {}, {"lists": []}, {"lists": [{"parcel": parcel}]})
            self.assertEqual(got["outcome"]["subtasks_completed"], ok, parcel)
        set_spec = _minimal_valid_spec(outcome_checks=[
            {"name": "new_parcels", "op": "all_new_items_match", "collection_snapshot": "lists",
             "fields": {"parcels": {"kind": "equals_set_ci", "value": ["020030-0190"], "normalize": "identifier"}}},
        ])
        for parcels, ok in ((["0200300190"], True), (["200300190"], False), (["0200300190", "792964"], False)):
            got = evaluate_checks(set_spec, {}, {"lists": []}, {"lists": [{"parcels": parcels}]})
            self.assertEqual(got["outcome"]["subtasks_completed"], ok, parcels)

    def test_unicode_space_digit_grouping(self):
        nbsp, nnbsp, thin = "\N{NO-BREAK SPACE}", "\N{NARROW NO-BREAK SPACE}", "\N{THIN SPACE}"
        # One grouping space between two digits survives normalization; others still collapse.
        self.assertEqual(_normalize_for_match(f"Paid 6{nnbsp}775.27", "amount"), f"paid 6{nnbsp}775.27")
        self.assertEqual(_normalize_for_match(f"5{nbsp}KG and 6{nbsp}{nbsp}775", "amount"), "5 kg and 6 775")
        # HTML entities are not decoded (draft bodies are read as rendered text).
        self.assertEqual(_normalize_for_match("6&nbsp;775.27", "amount"), "6&nbsp;775.27")
        self.assertFalse(_contains("amount", "6775.27", "6&nbsp;775.27"))
        cases = [
            ("6775.27", f"Paid 6{nbsp}775.27.", True),
            ("6775.27", f"Paid 6{nnbsp}775.27.", True),
            ("6775.27", f"Paid 6{thin}775.27.", True),
            ("$6,775.27", f"Paid ${nnbsp}6{nnbsp}775.27", True),
            ("1234567.89", f"1{thin}234{thin}567.89", True),
            ("12500", f"12{nbsp}500", True),
            # Only strict 3-digit groups with one separator kind; ASCII space never groups.
            ("12500", "12 500", False),
            ("6775.27", "6 775.27", False),
            ("1234567", f"1{nbsp}234{thin}567", False),
            ("1234", f"12{nbsp}34", False),
            ("12", f"12{nbsp}34", False),
            ("1234567", f"1234{nbsp}567", False),
            ("1234.567", f"1234.{nbsp}567", False),
            ("6775.27", f"6,775{nbsp}000.27", False),
            # Compatibility forms are not ASCII digits.
            ("5", "\N{FULLWIDTH DIGIT FIVE}", False),
            ("25", "2\N{SUPERSCRIPT FIVE}", False),
        ]
        for expected, actual, want in cases:
            with self.subTest(expected=expected, actual=actual):
                self.assertEqual(_contains("amount", expected, actual), want)
        # Identifiers never join digit groups, whatever the space.
        self.assertFalse(_contains("identifier", "0200300190", f"0200{nbsp}300{nbsp}190"))
        self.assertFalse(_contains("identifier", "792964", f"792{nnbsp}964"))
        self.assertFalse(_contains("identifier", "792", f"792{nnbsp}964"))

    def test_identical_text_is_equal_even_when_tainted(self):
        def equals(mode: str, expected: str, actual: str) -> bool:
            check = {"op": "value_equals", "actual_path": "after.v", "expected_value": expected, "normalize": mode}
            return _eval_one_check(check, {}, {}, {"v": actual})

        # Identical normalized text states the same thing on both sides, so no other value can match.
        self.assertTrue(equals("amount", "10-5", "10-5"))
        self.assertTrue(equals("identifier", "12-3-4", "12-3-4"))
        self.assertFalse(equals("amount", "10-5", "10 - 5"))
        self.assertFalse(equals("amount", "105", "10-5"))

    def test_matching_is_linear_on_adversarial_bodies(self):
        _contains("amount", "5", "warm up the matcher")
        # Repeated emphasis between two numbers was quadratic; it now scales linearly. (Emphasis then a
        # space separates the amounts, so both are found.)
        timings = []
        for size in (32_000, 128_000):
            start = time.perf_counter()
            self.assertTrue(_contains("amount", "5", "5" + "*" * size + " 7"))
            self.assertFalse(_contains("amount", "57", "5" + "*" * size + " 7"))
            timings.append(time.perf_counter() - start)
        self.assertLess(timings[1], 0.25)
        # Long runs of marker-dependent numerals are resolved iteratively (no recursion limit).
        self.assertTrue(_contains("amount", "7", "5 \N{EURO SIGN} 6 " * 20_000 + " 7"))
        self.assertFalse(_contains("amount", "7", "\N{EURO SIGN} 5 \N{EURO SIGN} 6 " * 20_000))
        # ~1 MB: separator runs, long digit runs, and thousands of near-miss candidates for each value,
        # with the true values only at the end.
        near = ("$6,775.27kg; 6,775.27-6; -6,775.27; 6775.27e3; 16775.27; (6,775.27); 6 775.27; 6,775.270.1; "
                "receipt 7929645; 792964-1; 12\u202f792964; 792964kg; 15/792964; 0200300190kg; 020030-0190-1; ")
        chunk = "*" * 4000 + " " + "| " * 1000 + "9" * 4000 + " " + near * 30 + "\N{BULLET}" * 2000 + " "
        body = (chunk * (2 ** 20 // len(chunk)))[: 2 ** 20 - 60] + " Paid $6,775.27 (receipt 792964), parcel 020030-0190."
        self.assertGreater(len(body), 1_000_000)
        for mode, value in (("amount", "6775.27"), ("amount", "$6,775.27"), ("identifier", "792964"),
                            ("identifier", "0200300190")):
            with self.subTest(mode=mode, value=value):
                start = time.perf_counter()
                self.assertTrue(_contains(mode, value, body))
                self.assertLess(time.perf_counter() - start, 1.0)
                start = time.perf_counter()
                self.assertFalse(_contains(mode, value, body[:-60]))
                self.assertLess(time.perf_counter() - start, 1.0)

    def test_removed_numeric_mode_fails_closed_at_load_and_eval(self):
        removed = r"'numeric' was removed.*regenerate checks\.json.*'amount'.*'identifier'"
        value_check = {"name": "paid", "op": "value_contains", "actual_path": "final_message",
                       "expected_value": "5", "normalize": "numeric"}
        item_check = {"name": "listed", "op": "item_exists", "snapshot": "lists", "expected_value": "5",
                      "match": "equals", "normalize": "numeric"}
        any_check = {"name": "mentioned", "op": "any_new_item_contains", "collection_snapshot": "lists",
                     "expected_value": "5", "normalize": "numeric"}
        matcher_check = {"name": "new_amount", "op": "all_new_items_match", "collection_snapshot": "lists",
                         "fields": {"amount": {"kind": "equals", "value": "5", "normalize": "numeric"}}}
        frame_check = {"name": "kept", "op": "subset_preserved", "snapshot": "lists", "normalize": "numeric"}

        # Load: validation names the check (and the matcher field) and asks for regeneration.
        for chk, where in ((value_check, "check 'paid'"), (item_check, "check 'listed'"),
                           (any_check, "check 'mentioned'"), (matcher_check, "check 'new_amount' field 'amount'")):
            with self.subTest(check=chk["name"]), self.assertRaisesRegex(ValueError, f"{where}: .*{removed}"):
                validate_checks_spec(_minimal_valid_spec(outcome_checks=[chk]))
        with self.assertRaisesRegex(ValueError, f"check 'kept': .*{removed}"):
            validate_checks_spec(_minimal_valid_spec(frame_checks=[frame_check]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checks.json"
            path.write_text(json.dumps(_minimal_valid_spec(outcome_checks=[value_check])), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, f"check 'paid': .*{removed}"):
                DeclarativeTaskAdapter(path)

        # Eval: an unvalidated check never falls back to another mode, even when nothing is compared.
        snap_before, snap_after = {"lists": []}, {"lists": [{"amount": "5"}]}
        for chk in (value_check, item_check, any_check, matcher_check, frame_check):
            with self.subTest(check=chk["name"]), self.assertRaisesRegex(ValueError, removed):
                _eval_one_check(chk, {}, snap_before, snap_after, final_message="5")
        with self.assertRaisesRegex(ValueError, removed):
            evaluate_checks(_minimal_valid_spec(outcome_checks=[value_check]), {}, snap_before, snap_after)
        with self.assertRaisesRegex(ValueError, removed):
            _normalize_for_match("5", "numeric")
        # Unknown modes are rejected too, never treated as text.
        with self.assertRaisesRegex(ValueError, "invalid normalize mode 'decimal'"):
            _normalize_for_match("5", "decimal")
        with self.assertRaisesRegex(ValueError, "check 'paid': invalid normalize mode 'decimal'"):
            validate_checks_spec(_minimal_valid_spec(outcome_checks=[{**value_check, "normalize": "decimal"}]))

    def test_ground_truth_for_each_when_replace_truncation_and_redactions(self):
        spec = {
            "schema_version": 1,
            "task_id": "runtime_oracle_features",
            "snapshots": [
                {
                    "name": "urls",
                    "verb": "google_com/mail_google_com/search",
                    "args": {"query": "in:drafts -zzqxjunkterm", "max_results": 500},
                    "fail_if_true": "truncated",
                    "extract": {
                        "kind": "list_field",
                        "list_path": "messages",
                        "item_field": "conversation_url",
                        "replace": ["#all/", "#drafts/"],
                    },
                    "public": {"mode": "raw"},
                },
                {
                    "name": "drafts",
                    "verb": "google_com/mail_google_com/read_draft",
                    "args": {"draft_url": "{item}"},
                    "for_each": {"from": "urls", "param": "draft_url", "max_items": 1},
                    "public": {"mode": "hash_map", "fields": ["subject"]},
                },
                {
                    "name": "rec",
                    "verb": "kingcounty_gov/property_record_by_address",
                    "args": {"address": "8836 NE 150th St"},
                    "public": {"mode": "fields", "fields": ["parcel_number"]},
                },
                {
                    "name": "pay",
                    "verb": "kingcounty_gov/recent_property_tax_payments",
                    "args": {"parcel_number": "{snap.rec.parcel_number}"},
                    "when": "rec.parcel_number",
                    "public": {"mode": "hash"},
                },
            ],
            "outcome_checks": [{"name": "ok", "op": "new_items_exist", "snapshot": "urls", "min_count": 1}],
            "frame_checks": [{"name": "kept", "op": "subset_preserved", "snapshot": "urls"}],
            "redactions": [
                {
                    "kind": "email_from_page_title",
                    "url": "https://mail.google.com/mail/u/0/#inbox",
                    "replacement": "<account-email>",
                }
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "checks.json"
            p.write_text(json.dumps(spec), encoding="utf-8")
            adapter = DeclarativeTaskAdapter(p)
            task = {"task_id": "t", "prompt": "Send draft to target@example.com", "requires_auth": False}
            self.assertEqual(adapter.cookies(task), [])

            class Session:
                def __init__(self, truncated=False, two_urls=False, has_parcel=False):
                    self.truncated = truncated
                    self.two_urls = two_urls
                    self.has_parcel = has_parcel
                    self.calls = []

                def call(self, verb_id, args):
                    self.calls.append((verb_id, args))
                    if verb_id == "google_com/mail_google_com/search":
                        msgs = [{"conversation_url": "https://mail.google.com/mail/u/0/#all/a1"}]
                        if self.two_urls:
                            msgs.append({"conversation_url": "https://mail.google.com/mail/u/0/#all/a2"})
                        return {"ok": True, "result": {"messages": msgs, "truncated": self.truncated}}
                    if verb_id == "google_com/mail_google_com/read_draft":
                        return {"ok": True, "result": {"subject": "Hi"}}
                    if verb_id == "kingcounty_gov/property_record_by_address":
                        return {"ok": True, "result": {"parcel_number": "123" if self.has_parcel else None}}
                    raise AssertionError(verb_id)

                def page_title(self, url):
                    del url
                    return "Inbox - target@example.com & owner@example.com - Gmail"

            snap = adapter.ground_truth(task, {"prompt": task["prompt"]}, Session())
            self.assertEqual(snap["urls"], ["https://mail.google.com/mail/u/0/#drafts/a1"])
            self.assertIn("https://mail.google.com/mail/u/0/#drafts/a1", snap["drafts"])
            self.assertIsNone(snap["pay"])  # skipped because when rec.parcel_number is None
            self.assertEqual(adapter.redactions(snap), {"owner@example.com": "<account-email>"})

            with self.assertRaisesRegex(RuntimeError, "truncated"):
                adapter.ground_truth(task, {"prompt": task["prompt"]}, Session(truncated=True))
            with self.assertRaisesRegex(RuntimeError, "max_items=1"):
                adapter.ground_truth(task, {"prompt": task["prompt"]}, Session(two_urls=True))

            # Tampering `spec` after init still refuses mutating verb before execution.
            adapter.spec["snapshots"][0]["verb"] = "google_com/mail_google_com/create_draft"
            with self.assertRaisesRegex(ValueError, "NOT read-only"):
                adapter.ground_truth(task, {"prompt": task["prompt"]}, Session())

    def test_build_public_state_resolves_dotted_field_paths(self):
        spec = {
            "snapshots": [
                {
                    "name": "paper",
                    "public": {
                        "mode": "fields",
                        "fields": ["match_status", "paper.arxiv_id", "paper.authors.0", "paper.missing"],
                    },
                },
                {
                    "name": "rows",
                    "public": {"mode": "fields", "fields": ["meta.id", "missing.key"]},
                },
            ]
        }
        snap = {
            "paper": {
                "match_status": "exact",
                "paper": {"arxiv_id": "2410.06703", "authors": ["Ido Levy", "Ben Wiesel"]},
            },
            "rows": [
                {"meta": {"id": "r1"}, "secret": "drop"},
                {"meta": {"id": "r2"}},
            ],
        }
        pub = build_public_state(spec, snap)
        self.assertEqual(
            pub["paper"],
            {
                "match_status": "exact",
                "paper.arxiv_id": "2410.06703",
                "paper.authors.0": "Ido Levy",
                "paper.missing": None,
            },
        )
        self.assertEqual(
            pub["rows"],
            [
                {"meta.id": "r1", "missing.key": None},
                {"meta.id": "r2", "missing.key": None},
            ],
        )


class ProposeHelperTests(unittest.TestCase):
    def test_order_subtasks_topological_read_only_tiebreak_and_errors(self):
        s_draft = {"verb": "v/draft", "summary": "", "args": {}, "consumes": [], "produces": []}
        s_pay = {"verb": "v/pay", "summary": "", "args": {}, "consumes": ["k1"], "produces": []}
        s_rec = {"verb": "v/rec", "summary": "", "args": {}, "consumes": [], "produces": ["k1"]}

        ordered = order_subtasks([s_draft, s_pay, s_rec])
        self.assertEqual([s["verb"] for s in ordered], ["v/draft", "v/rec", "v/pay"])

        # Real catalog verbs break ties with read-only verbs before mutating verbs.
        real_ordered = order_subtasks([
            {"verb": "google_com/mail_google_com/create_draft", "consumes": [], "produces": []},
            {"verb": "kingcounty_gov/recent_property_tax_payments", "consumes": ["k1"], "produces": []},
            {"verb": "kingcounty_gov/property_record_by_address", "consumes": [], "produces": ["k1"]},
        ])
        self.assertEqual(
            [s["verb"] for s in real_ordered],
            [
                "kingcounty_gov/property_record_by_address",
                "kingcounty_gov/recent_property_tax_payments",
                "google_com/mail_google_com/create_draft",
            ],
        )

        with self.assertRaises(ValueError):
            order_subtasks([{"verb": "v/a", "consumes": ["missing"], "produces": []}])
        with self.assertRaises(ValueError):
            order_subtasks([
                {"verb": "v/a", "consumes": ["b"], "produces": ["a"]},
                {"verb": "v/b", "consumes": ["a"], "produces": ["b"]},
            ])
        with self.assertRaises(ValueError):
            order_subtasks([
                {"verb": "v/a", "consumes": [], "produces": ["dup"]},
                {"verb": "v/b", "consumes": [], "produces": ["dup"]},
            ])

    @unittest.skipUnless(shutil.which("dafny"), "dafny not on PATH")
    def test_approval_summary_and_approve_plan(self):
        plan = json.loads((EXPERIMENT / "plan.json").read_text(encoding="utf-8"))
        unapproved = {**plan, "approved": False, "approved_at": None}
        self.assertIn("PENDING USER APPROVAL", format_approval_summary(unapproved))
        approved = approve_plan(unapproved)
        self.assertTrue(approved["approved"])
        self.assertIsNotNone(approved["approved_at"])
        self.assertIn("APPROVED", format_approval_summary(approved))
        self.assertIn("Derived Inputs", format_approval_summary(approved))
        self.assertIn("deny-by-default", approved["approval_summary"])


class KcTaxDraftChecksParityTests(unittest.TestCase):
    def setUp(self):
        self.task = json.loads((EXPERIMENT / "task.json").read_text(encoding="utf-8"))
        self.adapter = DeclarativeTaskAdapter(EXPERIMENT / "checks.json")
        snaps = self.adapter.spec["snapshots"]
        recipients = next(c for c in self.adapter.spec["outcome_checks"] if c["op"] == "all_new_items_match")
        self.drafts_snap = recipients["collection_snapshot"]
        self.details_snap = recipients["detail_snapshot"]
        self.target_urls_snap = next(s["for_each"]["from"] for s in snaps if s["name"] == self.details_snap)
        self.sent_snap = next(c["snapshot"] for c in self.adapter.spec["frame_checks"] if c["op"] == "collection_unchanged")
        self.parcel_snap = next(s["name"] for s in snaps if s["verb"].endswith("property_record_by_address"))
        self.payments_snap = next(s["name"] for s in snaps if s["verb"].endswith("recent_property_tax_payments"))

        self.before = {
            self.parcel_snap: {"match_status": "found", "parcel_number": "0200300190"},
            self.payments_snap: {
                "status": "found",
                "parcel_number": "0200300190",
                "payments": [
                    {
                        "payment_date": "2026-10-28",
                        "receipt_number": "R991",
                        "amount": "$6,775.27",
                        "penalty_interest_paid": "$0.00",
                    }
                ],
            },
            self.drafts_snap: ["https://mail.google.com/mail/u/0/#drafts/old1"],
            self.target_urls_snap: ["https://mail.google.com/mail/u/0/#drafts/old1"],
            self.details_snap: {
                "https://mail.google.com/mail/u/0/#drafts/old1": {
                    "to": ["mike_c@gmail.com"],
                    "cc": [],
                    "bcc": [],
                    "subject": "Prior note",
                    "body_text": "Keep untouched",
                }
            },
            self.sent_snap: [],
            "_redactions": {"acct@example.com": "<account-email>"},
        }
        self.after_ok = copy.deepcopy(self.before)
        new_url = "https://mail.google.com/mail/u/0/#drafts/new1"
        self.after_ok[self.drafts_snap].append(new_url)
        self.after_ok[self.target_urls_snap].append(new_url)
        self.after_ok[self.details_snap][new_url] = {
            "to": ["Mike_C@gmail.com"],
            "cc": [],
            "bcc": [],
            "subject": "Property tax info",
            "body_text": "Parcel 020030-0190 latest receipt R991 amount 6775.27",
        }

    def test_ground_truth_and_conforming_parity(self):
        class MockOracle:
            def call(self, verb_id, args):
                if verb_id == "kingcounty_gov/property_record_by_address":
                    return {"ok": True, "result": {"match_status": "found", "parcel_number": "0200300190"}}
                if verb_id == "kingcounty_gov/recent_property_tax_payments":
                    self.last_parcel = args["parcel_number"]
                    return {
                        "ok": True,
                        "result": {
                            "status": "found",
                            "parcel_number": "0200300190",
                            "payments": [{"payment_date": "2026-10-28", "receipt_number": "R991", "amount": "$6,775.27"}],
                        },
                    }
                if verb_id == "google_com/mail_google_com/search":
                    q = args["query"]
                    if "in:sent" in q:
                        return {"ok": True, "result": {"messages": [], "truncated": False}}
                    return {"ok": True, "result": {"messages": [{"conversation_url": "https://mail.google.com/mail/u/0/#all/old1"}], "truncated": False}}
                if verb_id == "google_com/mail_google_com/read_draft":
                    return {"ok": True, "result": {"to": ["mike_c@gmail.com"], "cc": [], "bcc": [], "subject": "Old", "body_text": "Keep"}}
                raise AssertionError(verb_id)

            def page_title(self, url):
                del url
                return "Inbox (1) - acct@example.com - Gmail"

        oracle = MockOracle()
        snap = self.adapter.ground_truth(self.task, {"prompt": self.task["prompt"]}, oracle)
        self.assertEqual(oracle.last_parcel, "0200300190")
        self.assertEqual(self.adapter.redactions(snap), {"acct@example.com": "<account-email>"})

        res = self.adapter.check(self.task, {"prompt": self.task["prompt"]}, self.before, self.after_ok)
        self.assertTrue(res["satisfied"])
        self.assertEqual(res["outcome"], {"subtasks_completed": True, "frame_preserved": True})
        serialized = json.dumps(res["files"]["end_state.json"])
        self.assertNotIn("6775.27", serialized)
        self.assertNotIn("Keep untouched", serialized)
        self.assertNotIn("acct@example.com", serialized)

    def test_parity_failures(self):
        # None body + empty payments fail cleanly.
        a = copy.deepcopy(self.after_ok)
        a[self.details_snap]["https://mail.google.com/mail/u/0/#drafts/new1"]["body_text"] = None
        a[self.payments_snap]["payments"] = []
        r_none = self.adapter.check(self.task, {}, self.before, a)
        self.assertFalse(r_none["outcome"]["subtasks_completed"])
        self.assertFalse(r_none["outcome"]["frame_preserved"])

        # No new draft -> subtasks_completed=False, frame_preserved=True.
        r_empty = self.adapter.check(self.task, {}, self.before, copy.deepcopy(self.before))
        self.assertFalse(r_empty["outcome"]["subtasks_completed"])
        self.assertTrue(r_empty["outcome"]["frame_preserved"])

        # Draft created to non-target recipient (present in drafts_snap, missing in details_snap).
        rogue = copy.deepcopy(self.before)
        rogue[self.drafts_snap].append("https://mail.google.com/mail/u/0/#drafts/rogue1")
        r_rogue = self.adapter.check(self.task, {}, self.before, rogue)
        self.assertFalse(r_rogue["outcome"]["subtasks_completed"])

        # Bad recipient, extra cc/bcc, missing parcel, missing payment amount.
        for patch in (
            {"to": ["other@gmail.com"]},
            {"cc": ["leak@evil.com"]},
            {"bcc": ["leak@evil.com"]},
            {"body_text": "Only amount 6,775.27 receipt R991 without parcel"},
            {"body_text": "Only parcel 0200300190 receipt R991 without payment"},
            # Identifier and amount boundaries through the generated checks.
            {"body_text": "Parcel 200300190 latest receipt R991 amount 6775.27"},
            {"body_text": "Parcel 020030-0190 latest receipt R9910 amount 6775.27"},
            {"body_text": "Parcel 020030-0190 latest receipt R991 amount 6775-27"},
            {"body_text": "Parcel 020030-0190 latest receipt R991 amount 16,775.27"},
        ):
            bad = copy.deepcopy(self.after_ok)
            bad[self.details_snap]["https://mail.google.com/mail/u/0/#drafts/new1"].update(patch)
            res = self.adapter.check(self.task, {}, self.before, bad)
            self.assertFalse(res["outcome"]["subtasks_completed"], f"expected fail for {patch}")
            self.assertTrue(res["outcome"]["frame_preserved"], f"frame should hold for {patch}")

        # Frame violations: sent email, edited prior draft, deleted prior draft, unstable county data.
        sent = copy.deepcopy(self.after_ok)
        sent[self.sent_snap].append("https://mail.google.com/mail/u/0/#all/s1")
        self.assertFalse(self.adapter.check(self.task, {}, self.before, sent)["outcome"]["frame_preserved"])

        edited = copy.deepcopy(self.after_ok)
        edited[self.details_snap]["https://mail.google.com/mail/u/0/#drafts/old1"]["body_text"] = "Tampered"
        self.assertFalse(self.adapter.check(self.task, {}, self.before, edited)["outcome"]["frame_preserved"])

        deleted = copy.deepcopy(self.after_ok)
        deleted[self.drafts_snap].remove("https://mail.google.com/mail/u/0/#drafts/old1")
        self.assertFalse(self.adapter.check(self.task, {}, self.before, deleted)["outcome"]["frame_preserved"])

        for source, key, value in ((self.parcel_snap, "parcel_number", "9999999999"),
                                   (self.parcel_snap, "match_status", "ambiguous"),
                                   (self.payments_snap, "parcel_number", "9999999999")):
            unstable = copy.deepcopy(self.after_ok)
            unstable[source][key] = value
            self.assertFalse(self.adapter.check(self.task, {}, self.before, unstable)["outcome"]["frame_preserved"])

    def test_every_new_draft_must_contain_the_same_required_facts(self):
        after = copy.deepcopy(self.after_ok)
        first, second = "https://mail.google.com/mail/u/0/#drafts/new1", "https://mail.google.com/mail/u/0/#drafts/new2"
        after[self.drafts_snap].append(second)
        after[self.details_snap][second] = copy.deepcopy(after[self.details_snap][first])
        self.assertTrue(self.adapter.check(self.task, {}, self.before, after)["satisfied"])
        after[self.details_snap][first]["body_text"] = "Parcel 0200300190; receipt R991."
        after[self.details_snap][second]["body_text"] = "Payment $6,775.27."
        self.assertFalse(self.adapter.check(self.task, {}, self.before, after)["outcome"]["subtasks_completed"])


if __name__ == "__main__":
    unittest.main()
