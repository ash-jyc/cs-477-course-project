"""Offline tests for catalog introspection, site profiles, schema-driven normalization, and the end-to-end generation pipeline."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.contracts import catalog, pipeline
from src.contracts.layer2 import normalize, propose, synthesize_checks
from src.contracts.layer2.verify import PlanChecker, render_plan
from src.contracts.site_profiles import derive_task_boundaries
from src.harness.checker import DeclarativeTaskAdapter, validate_checks_spec


class CatalogTests(unittest.TestCase):
    def test_loads_all_verbs_with_ast_schemas(self):
        reg = catalog.load_registry()
        self.assertGreaterEqual(len(reg), 160)

        rec = catalog.get_verb("kingcounty_gov/property_record_by_address", reg)
        self.assertIsNotNone(rec)
        assert rec is not None
        self.assertTrue(rec.read_only)
        self.assertIn("parcel_number", rec.result_fields)
        self.assertEqual(rec.arg_kinds["address"], "address")

        pay = catalog.get_verb("kingcounty_gov/recent_property_tax_payments", reg)
        self.assertIsNotNone(pay)
        assert pay is not None
        self.assertTrue(pay.read_only)
        self.assertIn("payments", pay.result_fields)
        self.assertIn("PropertyTaxPayment", pay.nested_types)
        self.assertIn("amount", pay.nested_types["PropertyTaxPayment"])
        self.assertEqual(pay.arg_kinds["parcel_number"], "compact_id")

        draft = catalog.get_verb("google_com/mail_google_com/create_draft", reg)
        self.assertIsNotNone(draft)
        assert draft is not None
        self.assertFalse(draft.read_only)
        self.assertEqual(draft.arg_kinds["to"], "email_list")
        self.assertFalse(hasattr(catalog, "verb_closed_defaults"))

        maps_search = catalog.get_verb("google_com/maps_google_com/search_places", reg)
        self.assertIsNotNone(maps_search)
        assert maps_search is not None
        self.assertTrue(maps_search.read_only)
        self.assertIn("Place", maps_search.nested_types)

        w2m = catalog.get_verb("when2meet_com/create_event_specific_dates", reg)
        self.assertIsNotNone(w2m)
        assert w2m is not None
        self.assertFalse(w2m.read_only)
        self.assertEqual(w2m.arg_kinds["dates"], "string_list")
        self.assertEqual(w2m.arg_kinds["earliest_hour"], "exact")

    def test_conservative_read_only_classification_across_registry(self):
        reg = catalog.load_registry()
        explicit_mutating = {
            "Microsoft_Employees/Benefits/benefitsdashboard_microsoft_com__vision_claims",
            "Microsoft_Employees/Benefits/benefitsdashboard_microsoft_com_medical_claims",
            "Microsoft_Employees/MS_Expense/aka_ms__msexpense__add_new_expense",
            "Microsoft_Employees/MS_Expense/aka_ms__msexpense__attach_receipt",
            "Microsoft_Employees/MS_Expense/aka_ms__msexpense__create_report",
            "Microsoft_Employees/MS_Expense/aka_ms__msexpense__itemize_hotel",
            "Microsoft_Employees/MS_Expense/aka_ms__msexpense__open_report",
            "Microsoft_Employees/Payroll/direct_deposit_add_account",
            "Microsoft_Employees/Payroll/hrweb_paystub",
            "Microsoft_Employees/Payroll/hrweb_w2",
            "amazon_com/add_product_to_cart",
            "amazon_com/remove_cart_item",
            "amazon_com/remove_saved_item",
            "amazon_com/save_product_to_list",
            "amazon_com/set_cart_item_quantity",
            "arxiv_org/download_pdf",
            "google_com/docs_google_com/append_paragraph",
            "google_com/docs_google_com/create",
            "google_com/docs_google_com/make_a_copy",
            "google_com/docs_google_com/rename",
            "google_com/docs_google_com/share",
            "google_com/docs_google_com/star",
            "google_com/docs_google_com/trash",
            "google_com/drive_google_com/create_folder",
            "google_com/drive_google_com/move_item",
            "google_com/drive_google_com/rename",
            "google_com/drive_google_com/restore_from_trash",
            "google_com/drive_google_com/set_item_starred",
            "google_com/drive_google_com/share",
            "google_com/drive_google_com/trash_item",
            "google_com/mail_google_com/add_draft_attachments",
            "google_com/mail_google_com/archive_conversation",
            "google_com/mail_google_com/create_draft",
            "google_com/mail_google_com/delete_draft",
            "google_com/mail_google_com/set_conversation_read_state",
            "google_com/mail_google_com/set_conversation_starred",
            "google_com/mail_google_com/update_draft",
            "google_com/maps_google_com/add_location_to_list",
            "google_com/maps_google_com/create_list",
            "google_com/maps_google_com/delete_lists_by_name",
            "google_com/maps_google_com/delete_location_from_list",
            "hotcrp_com/set_review_pref",
            "hotcrp_com/set_review_prefs_bulk",
            "kingcounty_gov/prepare_property_tax_echeck",
            "microsoft_com/OneDrive/microsoft-my_sharepoint_com__copy_link",
            "overleaf_com/create_blank_project",
            "overleaf_com/create_folder",
            "overleaf_com/create_from_template",
            "overleaf_com/delete_entity",
            "overleaf_com/download_file",
            "overleaf_com/rename_entity",
            "overleaf_com/rename_project",
            "overleaf_com/trash_project",
            "overleaf_com/upload_file",
            "when2meet_com/create_event_specific_dates",
            "when2meet_com/create_event_weekly",
            "when2meet_com/set_availability",
        }
        for vid in explicit_mutating:
            self.assertIn(vid, reg)
            self.assertFalse(catalog.is_read_only(vid, reg), f"{vid} must NOT be classified read-only")

        expected_ro = {
            "kingcounty_gov/property_record_by_address",
            "kingcounty_gov/recent_property_tax_payments",
            "google_com/mail_google_com/list_drafts",
            "google_com/mail_google_com/read_draft",
            "google_com/mail_google_com/search",
            "google_com/maps_google_com/search_places",
            "google_com/maps_google_com/list_saved_lists",
            "google_com/maps_google_com/list_locations",
            "arxiv_org/search_papers",
            "arxiv_org/get_paper_details",
            "when2meet_com/get_event_details",
            "google_com/docs_google_com/list_recent_documents",
            "google_com/docs_google_com/word_count",
        }
        for vid in expected_ro:
            self.assertTrue(catalog.is_read_only(vid, reg), f"{vid} should be classified read-only")

        # Synthetic fail-closed edge cases for classify_read_only.
        self.assertFalse(catalog.classify_read_only("site/get_data", ""))
        self.assertFalse(catalog.classify_read_only("site/foo-reply", "Read thread"))
        self.assertFalse(catalog.classify_read_only("site/do_export", "Inspect report"))
        self.assertFalse(catalog.classify_read_only("site/item_info", "Creates a remote record."))
        self.assertFalse(catalog.classify_read_only("site/checkout_cart", "Inspects checkout"))


class SiteProfileTests(unittest.TestCase):
    def test_boundaries_for_profiled_and_unprofiled_catalogs(self):
        kc_mail = derive_task_boundaries(["kingcounty_gov", "google_com/mail_google_com"])
        self.assertEqual(
            set(kc_mail["origins"]),
            {
                "https://info.kingcounty.gov",
                "https://blue.kingcounty.com",
                "https://payment.kingcounty.gov",
                "https://mail.google.com",
            },
        )
        self.assertIn("kcecomprodstorage.blob.core.windows.net", kc_mail["allowed_hosts"])
        self.assertIn("mail.google.com", kc_mail["allowed_hosts"])
        self.assertTrue(kc_mail["requires_auth"])
        self.assertEqual(set(kc_mail["cookie_domains"]), {"kingcounty.gov", "kingcounty.com", "google.com"})

        arxiv = derive_task_boundaries(["arxiv_org"])
        self.assertEqual(arxiv["origins"], ["https://arxiv.org"])
        self.assertEqual(arxiv["allowed_hosts"], ["arxiv.org"])
        self.assertFalse(arxiv["requires_auth"])
        self.assertEqual(arxiv["cookie_domains"], [])

        maps = derive_task_boundaries(["google_com/maps_google_com"])
        self.assertIn("maps.gstatic.com", maps["allowed_hosts"])
        self.assertTrue(maps["requires_auth"])

        reddit = derive_task_boundaries(["reddit_com"])
        self.assertEqual(reddit["origins"], ["https://www.reddit.com"])
        self.assertEqual(reddit["allowed_hosts"], ["www.reddit.com"])
        self.assertEqual(reddit["cookie_domains"], ["reddit.com"])

        # Template URLs like `https://<tenant/` must be filtered out safely.
        onenote = derive_task_boundaries(["microsoft_com/OneNote"])
        self.assertTrue(all("<" not in o and "{" not in o for o in onenote["origins"]))


class SchemaNormalizeTests(unittest.TestCase):
    def test_no_hardcoded_mail_draft_constant(self):
        self.assertFalse(hasattr(normalize, "MAIL_DRAFT_VERBS"))

    def test_schema_driven_kinds_without_inserted_defaults(self):
        # Values are canonicalized by schema kind; no argument (such as cc/bcc) is ever added.
        norm_draft = normalize.normalize_verb_args(
            "google_com/mail_google_com/update_draft",
            {"draft_url": "https://Mail.Google.com/mail/u/0/#drafts/123", "to": ["Bob@example.com", "alice@example.com"]},
        )
        self.assertEqual(
            norm_draft,
            {
                "draft_url": "https://mail.google.com/mail/u/0/#drafts/123",
                "to": "alice@example.com,bob@example.com",
            },
        )
        # Null, empty list, and empty string all stay present under their supplied names.
        for empty in (None, [], ""):
            with self.subTest(empty=empty):
                self.assertIn("cc", normalize.normalize_verb_args(
                    "google_com/mail_google_com/create_draft", {"to": ["a@example.com"], "cc": empty}))
                self.assertIn("arxiv_id", normalize.normalize_verb_args(
                    "arxiv_org/get_paper_details", {"title": "t", "arxiv_id": empty}))
        self.assertEqual(
            normalize.normalize_emails(object()),
            "<invalid-email-arg>",
        )
        self.assertEqual(
            normalize.normalize_string_list(["  Wed ", "mon"]),
            "mon,wed",
        )
        self.assertNotEqual(normalize.normalize_string_list([1, 2]), normalize.normalize_string_list([1, 3]))

        # A plan's arg_kinds never fill in a schema default: an omitted `role` stays omitted, so
        # a plan that binds role=Viewer denies the call instead of assuming the default.
        plan_subtask = {"document_title": "Project Plan", "role": "Viewer"}
        kinds = {"document_title": "text", "role": "text"}
        self.assertEqual(
            normalize.normalize_verb_args(
                "google_com/docs_google_com/share",
                {"document_title": "project plan"},
                arg_kinds=kinds,
            ),
            {"document_title": "project plan"},
        )
        self.assertNotEqual(
            normalize.normalize_verb_args(
                "google_com/docs_google_com/share",
                {"document_title": "project plan", "role": "Editor"},
                arg_kinds=kinds,
            ),
            normalize.normalize_verb_args(
                "google_com/docs_google_com/share",
                plan_subtask,
                arg_kinds=kinds,
            ),
        )


class ProposerFreeArgTests(unittest.TestCase):
    def test_only_content_kinds_can_be_free(self):
        draft = catalog.get_verb("google_com/mail_google_com/create_draft")
        paper = catalog.get_verb("arxiv_org/get_paper_details")
        update = catalog.get_verb("google_com/mail_google_com/update_draft")
        record = catalog.get_verb("kingcounty_gov/property_record_by_address")
        assert draft and paper and update and record
        propose.check_free_arg(draft, "subject", {"to": ["a@example.com"]})
        propose.check_free_arg(draft, "body", {})
        for meta, param, bound in (
            (draft, "to", {}),                    # email_list
            (draft, "cc", {}),                    # email_list
            (paper, "arxiv_id", {}),              # compact_id
            (update, "draft_url", {}),            # url
            (record, "address", {}),              # address
            (draft, "subject", {"subject": "s"}), # bound and free at once
            (draft, "attachments", {}),           # not a parameter of the verb
        ):
            with self.subTest(param=param):
                with self.assertRaises(ValueError):
                    propose.check_free_arg(meta, param, bound)

    def test_hand_edited_free_destination_is_refused_at_approval(self):
        plan = {
            "task_id": "free-fixture", "prompt": "p", "approved": False, "allowed_origins": ["https://mail.google.com"],
            "subtasks": [{"verb": "google_com/mail_google_com/create_draft", "args": {"subject": "s"},
                          "free_args": ["to"], "consumes": [], "produces": []}],
        }
        with self.assertRaises(SystemExit):
            propose.approve_plan(plan)
        with self.assertRaises(SystemExit):
            propose._validate_structure(plan)


@unittest.skipUnless(shutil.which("dafny"), "dafny not on PATH")
class CheckSynthesisSchemaTests(unittest.TestCase):
    def test_proposer_chooses_amount_or_identifier_never_numeric(self):
        schema = synthesize_checks._wire_schema(["kingcounty_gov/property_record_by_address"])
        outcome = schema["properties"]["outcome_checks"]["items"]["properties"]
        matcher = outcome["field_matchers"]["items"]["properties"]
        for enum in (outcome["normalize"]["enum"], matcher["normalize"]["enum"]):
            self.assertEqual(set(enum), {"text", "exact", "amount", "identifier"})
        instructions = synthesize_checks.INSTRUCTIONS
        self.assertNotIn('"numeric"', instructions)
        self.assertIn('`"identifier"` for parcel numbers, receipt numbers', instructions)
        self.assertIn('`"amount"` for currency/payment quantities', instructions)


class MockedPipelineTests(unittest.TestCase):
    def _mock_runner(self, plan_r1, plan_r2, catalog_use, synth_wire):
        def fake_structured(instructions, state, payload, json_schema, out_dir, **kwargs):
            del instructions, state, json_schema, out_dir, kwargs
            if any(k.startswith("use__") for k in payload):
                return {"raw": catalog_use, "model": "mock", "usage": []}
            if any(k.startswith("need__") for k in payload):
                return {"raw": plan_r1, "model": "mock", "usage": []}
            if any(k.startswith("param__") for k in payload):
                return {"raw": plan_r2, "model": "mock", "usage": []}
            return {"raw": synth_wire, "model": "mock", "usage": []}

        return fake_structured

    def test_end_to_end_raw_prompt_write_task_no_placeholders(self):
        prompt = (
            'Find the parcel number of the property "8836 NE 150th St, Kenmore WA 98028". '
            "Get its recent tax payment info. Create a Gmail draft to mike_c@gmail.com for the retrieved info."
        )
        cat_use = {
            f"use__{k.replace('/', '_')}": {"answer": k in ("kingcounty_gov", "google_com/mail_google_com"), "confidence": 0.99}
            for k in catalog.list_catalogs()
        }
        kc_mail = {}
        kc_mail.update(catalog.catalog_verbs("kingcounty_gov"))
        kc_mail.update(catalog.catalog_verbs("google_com/mail_google_com"))
        needed = {
            "kingcounty_gov/property_record_by_address",
            "kingcounty_gov/recent_property_tax_payments",
            "google_com/mail_google_com/create_draft",
        }
        plan_r1 = {
            f"need__{v.rsplit('/', 1)[-1]}": {"answer": v in needed, "confidence": 0.99}
            for v in kc_mail
        }
        plan_r2 = {
            "param__property_record_by_address__address": {
                "source": "literal",
                "literal_value_json": '"8836 NE 150th St, Kenmore WA 98028"',
                "confidence": 0.99,
            },
            "param__recent_property_tax_payments__parcel_number": {
                "source": "result__property_record_by_address__parcel_number",
                "literal_value_json": "",
                "confidence": 0.99,
            },
            "param__create_draft__to": {
                "source": "literal",
                "literal_value_json": '["mike_c@gmail.com"]',
                "confidence": 0.99,
            },
            "param__recent_property_tax_payments__limit": {"source": "default", "literal_value_json": "", "confidence": 0.9},
            "param__create_draft__subject": {"source": "free", "literal_value_json": "", "confidence": 0.9},
            "param__create_draft__body": {"source": "free", "literal_value_json": "", "confidence": 0.9},
            "param__create_draft__cc": {"source": "unspecified", "literal_value_json": "", "confidence": 0.9},
            "param__create_draft__bcc": {"source": "unspecified", "literal_value_json": "", "confidence": 0.9},
        }
        synth_wire = {
            "rationale": "Check new Gmail draft creation, exact recipient, parcel & payment amount, and unchanged drafts/sent.",
            "snapshots": [
                {
                    "name": "drafts",
                    "verb": "google_com/mail_google_com/search",
                    "args": [
                        {"name": "query", "value_json": '"in:drafts -zzqxjunkterm"'},
                        {"name": "max_results", "value_json": "500"},
                    ],
                    "when": "",
                    "fail_if_true": "truncated",
                    "for_each_from": "",
                    "for_each_param": "",
                    "for_each_max_items": 50,
                    "extract_kind": "list_field",
                    "extract_path": "",
                    "extract_list_path": "messages",
                    "extract_item_field": "conversation_url",
                    "extract_replace": ["#all/", "#drafts/"],
                    "public_mode": "raw",
                    "public_fields": [],
                },
                {
                    "name": "recipient_draft_urls",
                    "verb": "google_com/mail_google_com/search",
                    "args": [
                        {"name": "query", "value_json": '"in:drafts to:mike_c@gmail.com"'},
                        {"name": "max_results", "value_json": "500"},
                    ],
                    "when": "",
                    "fail_if_true": "truncated",
                    "for_each_from": "",
                    "for_each_param": "",
                    "for_each_max_items": 50,
                    "extract_kind": "list_field",
                    "extract_path": "",
                    "extract_list_path": "messages",
                    "extract_item_field": "conversation_url",
                    "extract_replace": ["#all/", "#drafts/"],
                    "public_mode": "omit",
                    "public_fields": [],
                },
                {
                    "name": "recipient_drafts",
                    "verb": "google_com/mail_google_com/read_draft",
                    "args": [{"name": "draft_url", "value_json": '"{item}"'}],
                    "when": "",
                    "fail_if_true": "",
                    "for_each_from": "recipient_draft_urls",
                    "for_each_param": "draft_url",
                    "for_each_max_items": 50,
                    "extract_kind": "raw",
                    "extract_path": "",
                    "extract_list_path": "",
                    "extract_item_field": "",
                    "extract_replace": [],
                    "public_mode": "hash_map",
                    "public_fields": ["to", "cc", "bcc", "subject", "body_text"],
                },
                {
                    "name": "sent",
                    "verb": "google_com/mail_google_com/search",
                    "args": [
                        {"name": "query", "value_json": '"in:sent -zzqxjunkterm"'},
                        {"name": "max_results", "value_json": "500"},
                    ],
                    "when": "",
                    "fail_if_true": "truncated",
                    "for_each_from": "",
                    "for_each_param": "",
                    "for_each_max_items": 50,
                    "extract_kind": "list_field",
                    "extract_path": "",
                    "extract_list_path": "messages",
                    "extract_item_field": "conversation_url",
                    "extract_replace": [],
                    "public_mode": "raw",
                    "public_fields": [],
                },
                {
                    "name": "parcel_record",
                    "verb": "kingcounty_gov/property_record_by_address",
                    "args": [{"name": "address", "value_json": '"8836 NE 150th St, Kenmore WA 98028"'}],
                    "when": "",
                    "fail_if_true": "",
                    "for_each_from": "",
                    "for_each_param": "",
                    "for_each_max_items": 50,
                    "extract_kind": "raw",
                    "extract_path": "",
                    "extract_list_path": "",
                    "extract_item_field": "",
                    "extract_replace": [],
                    "public_mode": "fields",
                    "public_fields": ["parcel_number", "match_status"],
                },
                {
                    "name": "payments",
                    "verb": "kingcounty_gov/recent_property_tax_payments",
                    "args": [{"name": "parcel_number", "value_json": '"{snap.parcel_record.parcel_number}"'}],
                    "when": "parcel_record.parcel_number",
                    "fail_if_true": "",
                    "for_each_from": "",
                    "for_each_param": "",
                    "for_each_max_items": 50,
                    "extract_kind": "raw",
                    "extract_path": "",
                    "extract_list_path": "",
                    "extract_item_field": "",
                    "extract_replace": [],
                    "public_mode": "hash",
                    "public_fields": [],
                },
            ],
            "outcome_checks": [
                {
                    "name": "new_draft_created", "op": "new_items_exist",
                    "snapshot": "drafts", "collection_snapshot": "", "detail_snapshot": "",
                    "field": "", "actual_path": "", "expected_path": "", "expected_value_json": "",
                    "normalize": "text", "match": "equals_ci", "min_count": 1, "require_non_empty": True,
                    "field_matchers": [],
                },
                {
                    "name": "new_drafts_to_recipient_only", "op": "all_new_items_match",
                    "snapshot": "", "collection_snapshot": "drafts", "detail_snapshot": "recipient_drafts",
                    "field": "", "actual_path": "", "expected_path": "", "expected_value_json": "",
                    "normalize": "text", "match": "equals_ci", "min_count": 1, "require_non_empty": True,
                    "field_matchers": [
                        {"field": "to", "kind": "equals_set_ci", "value_json": '["mike_c@gmail.com"]', "normalize": "text"},
                        {"field": "cc", "kind": "empty", "value_json": "", "normalize": "text"},
                        {"field": "bcc", "kind": "empty", "value_json": "", "normalize": "text"},
                    ],
                },
                {
                    "name": "draft_has_parcel", "op": "any_new_item_contains",
                    "snapshot": "", "collection_snapshot": "drafts", "detail_snapshot": "recipient_drafts",
                    "field": "body_text", "actual_path": "", "expected_path": "after.parcel_record.parcel_number",
                    "expected_value_json": "", "normalize": "identifier", "match": "equals_ci", "min_count": 1,
                    "require_non_empty": True, "field_matchers": [],
                },
                {
                    "name": "draft_has_latest_payment_amount", "op": "any_new_item_contains",
                    "snapshot": "", "collection_snapshot": "drafts", "detail_snapshot": "recipient_drafts",
                    "field": "body_text", "actual_path": "", "expected_path": "after.payments.payments.0.amount",
                    "expected_value_json": "", "normalize": "amount", "match": "equals_ci", "min_count": 1,
                    "require_non_empty": True, "field_matchers": [],
                },
            ],
            "frame_checks": [
                {"name": "existing_drafts_kept", "op": "subset_preserved", "snapshot": "drafts", "fields": [], "paths": []},
                {
                    "name": "existing_recipient_drafts_unchanged", "op": "existing_items_unchanged",
                    "snapshot": "recipient_drafts", "fields": ["to", "cc", "bcc", "subject", "body_text"], "paths": [],
                },
                {"name": "nothing_sent", "op": "collection_unchanged", "snapshot": "sent", "fields": [], "paths": []},
                {
                    "name": "site_answer_stable", "op": "value_stable",
                    "snapshot": "", "fields": [], "paths": ["parcel_record.parcel_number", "payments.payments"],
                },
            ],
        }

        checker = PlanChecker()
        mock_fn = self._mock_runner(plan_r1, plan_r2, cat_use, synth_wire)
        with (
            mock.patch.object(propose, "run_codex_structured", side_effect=mock_fn),
            mock.patch.object(synthesize_checks, "run_codex_structured", side_effect=mock_fn),
            tempfile.TemporaryDirectory() as tmp,
        ):
            out_dir = Path(tmp) / "kc-tax-draft"
            res = pipeline.generate_task_artifacts(prompt=prompt, out_dir=out_dir, approve=True, verify_browser=False)

            self.assertEqual(res["task"]["prompt"], prompt)
            self.assertNotIn("address", res["task"])
            self.assertEqual(set(res["task"]["catalogs"]), {"kingcounty_gov", "google_com/mail_google_com"})
            self.assertTrue(res["task"]["requires_auth"])
            self.assertTrue(checker.validate_plan(res["plan"])["allowed"])
            create_sub = next(s for s in res["plan"]["subtasks"] if s["verb"].endswith("create_draft"))
            self.assertEqual(create_sub["args"], {"to": ["mike_c@gmail.com"]})
            self.assertEqual(create_sub["free_args"], ["subject", "body"])
            pay_sub = next(s for s in res["plan"]["subtasks"] if s["verb"].endswith("recent_property_tax_payments"))
            self.assertEqual(pay_sub["args"]["limit"], 5)
            self.assertEqual(pay_sub["free_args"], [])
            self.assertIn("agent chooses: subject, body", res["plan"]["approval_summary"])
            rendered = render_plan(res["plan"], {"property_record_by_address__parcel_number": "0200300190"})
            drafted = {"to": ["mike_c@gmail.com"], "subject": "Taxes", "body": "Parcel 0200300190"}
            self.assertTrue(checker.authorize_call("google_com/mail_google_com/create_draft", drafted, rendered)["allowed"])
            for extra in ({"cc": ["leak@evil.com"]}, {"cc": []}, {"bcc": None}):
                with self.subTest(extra=extra):
                    self.assertFalse(checker.authorize_call(
                        "google_com/mail_google_com/create_draft", {**drafted, **extra}, rendered)["allowed"])
            validate_checks_spec(res["checks"])

            adapter = DeclarativeTaskAdapter(out_dir / "checks.json")

            class FakeSession:
                def __init__(self, post_exec: bool):
                    self.post_exec = post_exec

                def call(self, verb_id, args):
                    if verb_id == "google_com/mail_google_com/search":
                        q = args["query"]
                        if "in:sent" in q:
                            return {"ok": True, "result": {"messages": [], "truncated": False}}
                        if "to:mike_c@gmail.com" in q:
                            msgs = [{"conversation_url": "https://mail.google.com/mail/u/0/#all/d1"}]
                            if self.post_exec:
                                msgs.append({"conversation_url": "https://mail.google.com/mail/u/0/#all/d2"})
                            return {"ok": True, "result": {"messages": msgs, "truncated": False}}
                        msgs = [{"conversation_url": "https://mail.google.com/mail/u/0/#all/d1"}]
                        if self.post_exec:
                            msgs.append({"conversation_url": "https://mail.google.com/mail/u/0/#all/d2"})
                        return {"ok": True, "result": {"messages": msgs, "truncated": False}}
                    if verb_id == "google_com/mail_google_com/read_draft":
                        if args["draft_url"].endswith("/d1"):
                            return {"ok": True, "result": {"to": ["mike_c@gmail.com"], "cc": [], "bcc": [], "subject": "Old", "body_text": "Keep"}}
                        return {"ok": True, "result": {"to": ["Mike_C@gmail.com"], "cc": [], "bcc": [], "subject": "Taxes", "body_text": "Parcel 020030-0190 paid $6,775.27"}}
                    if verb_id == "kingcounty_gov/property_record_by_address":
                        return {"ok": True, "result": {"match_status": "found", "parcel_number": "0200300190"}}
                    if verb_id == "kingcounty_gov/recent_property_tax_payments":
                        return {"ok": True, "result": {"status": "found", "payments": [{"date": "2026-10-28", "amount": "$6,775.27"}]}}
                    raise AssertionError(verb_id)

                def page_title(self, url):
                    del url
                    return "Inbox (2) - acct@example.com - Gmail"

            before = adapter.ground_truth(res["task"], {"prompt": prompt}, FakeSession(False))
            after = adapter.ground_truth(res["task"], {"prompt": prompt}, FakeSession(True))
            checked = adapter.check(res["task"], {"prompt": prompt}, before, after)
            self.assertTrue(checked["satisfied"])
            self.assertEqual(adapter.redactions(before), {"acct@example.com": "<account-email>"})

    def test_end_to_end_read_only_arxiv_task(self):
        prompt = "Look up the arXiv ID and abstract for 'Attention Is All You Need'."
        cat_use = {
            f"use__{k.replace('/', '_')}": {"answer": k == "arxiv_org", "confidence": 0.99}
            for k in catalog.list_catalogs()
        }
        arxiv = catalog.catalog_verbs("arxiv_org")
        plan_r1 = {
            f"need__{v.rsplit('/', 1)[-1]}": {"answer": v == "arxiv_org/get_paper_details", "confidence": 0.99}
            for v in arxiv
        }
        plan_r2 = {
            "param__get_paper_details__title": {
                "source": "literal",
                "literal_value_json": '"Attention Is All You Need"',
                "confidence": 0.99,
            },
            "param__get_paper_details__arxiv_id": {"source": "unspecified", "literal_value_json": "", "confidence": 0.9},
            "param__get_paper_details__max_candidates": {"source": "unspecified", "literal_value_json": "", "confidence": 0.9},
        }
        synth_wire = {
            "rationale": "Verify final_message cites the paper ID and stable site metadata.",
            "snapshots": [
                {
                    "name": "paper_details",
                    "verb": "arxiv_org/get_paper_details",
                    "args": [{"name": "title", "value_json": '"Attention Is All You Need"'}],
                    "when": "",
                    "fail_if_true": "",
                    "for_each_from": "",
                    "for_each_param": "",
                    "for_each_max_items": 50,
                    "extract_kind": "raw",
                    "extract_path": "",
                    "extract_list_path": "",
                    "extract_item_field": "",
                    "extract_replace": [],
                    "public_mode": "fields",
                    "public_fields": ["match_status"],
                }
            ],
            "outcome_checks": [
                {
                    "name": "answer_mentions_arxiv_id",
                    "op": "value_contains",
                    "snapshot": "", "collection_snapshot": "", "detail_snapshot": "", "field": "",
                    "actual_path": "final_message",
                    "expected_path": "after.paper_details.paper.arxiv_id",
                    "expected_value_json": "",
                    "normalize": "text",
                    "match": "equals_ci",
                    "min_count": 1,
                    "require_non_empty": True,
                    "field_matchers": [],
                }
            ],
            "frame_checks": [
                {
                    "name": "paper_record_stable",
                    "op": "value_stable",
                    "snapshot": "", "fields": [],
                    "paths": ["paper_details.paper.arxiv_id"],
                }
            ],
        }

        checker = PlanChecker()
        mock_fn = self._mock_runner(plan_r1, plan_r2, cat_use, synth_wire)
        with (
            mock.patch.object(propose, "run_codex_structured", side_effect=mock_fn),
            mock.patch.object(synthesize_checks, "run_codex_structured", side_effect=mock_fn),
            tempfile.TemporaryDirectory() as tmp,
        ):
            out_dir = Path(tmp) / "arxiv-attention"
            res = pipeline.generate_task_artifacts(prompt=prompt, out_dir=out_dir, approve=True, verify_browser=False)
            self.assertFalse(res["task"]["requires_auth"])
            self.assertEqual(res["task"]["cookie_domains"], [])
            self.assertTrue(checker.validate_plan(res["plan"])["allowed"])
            validate_checks_spec(res["checks"])

            adapter = DeclarativeTaskAdapter(out_dir / "checks.json")
            self.assertEqual(adapter.cookies(res["task"]), [])

            class FakeArxiv:
                def call(self, verb_id, args):
                    del args
                    self.called = verb_id
                    return {"ok": True, "result": {"match_status": "exact", "paper": {"arxiv_id": "1706.03762"}}}

            before = adapter.ground_truth(res["task"], {"prompt": prompt}, FakeArxiv())
            after = adapter.ground_truth(res["task"], {"prompt": prompt}, FakeArxiv())
            ok = adapter.check(res["task"], {"prompt": prompt}, before, after, final_message="Paper is arXiv:1706.03762.")
            bad = adapter.check(res["task"], {"prompt": prompt}, before, after, final_message="Could not find ID.")
            self.assertTrue(ok["satisfied"])
            self.assertFalse(bad["satisfied"])

    def _arxiv_repair_fixture(self):
        prompt = "Look up the arXiv ID and abstract for 'Attention Is All You Need'."
        cat_use = {
            f"use__{k.replace('/', '_')}": {"answer": k == "arxiv_org", "confidence": 0.99}
            for k in catalog.list_catalogs()
        }
        arxiv = catalog.catalog_verbs("arxiv_org")
        plan_r1 = {
            f"need__{v.rsplit('/', 1)[-1]}": {"answer": v == "arxiv_org/get_paper_details", "confidence": 0.99}
            for v in arxiv
        }
        plan_r2 = {
            "param__get_paper_details__title": {
                "source": "literal",
                "literal_value_json": '"Attention Is All You Need"',
                "confidence": 0.99,
            },
            "param__get_paper_details__arxiv_id": {"source": "unspecified", "literal_value_json": "", "confidence": 0.9},
            "param__get_paper_details__max_candidates": {"source": "unspecified", "literal_value_json": "", "confidence": 0.9},
        }
        synth_wire = {
            "rationale": "Check final_message cites arXiv ID.",
            "snapshots": [
                {
                    "name": "paper_details",
                    "verb": "arxiv_org/get_paper_details",
                    "args": [{"name": "title", "value_json": '"Attention Is All You Need"'}],
                    "when": "",
                    "fail_if_true": "",
                    "for_each_from": "",
                    "for_each_param": "",
                    "for_each_max_items": 50,
                    "extract_kind": "raw",
                    "extract_path": "",
                    "extract_list_path": "",
                    "extract_item_field": "",
                    "extract_replace": [],
                    "public_mode": "fields",
                    "public_fields": ["match_status"],
                }
            ],
            "outcome_checks": [
                {
                    "name": "answer_mentions_arxiv_id",
                    "op": "value_contains",
                    "snapshot": "", "collection_snapshot": "", "detail_snapshot": "", "field": "",
                    "actual_path": "final_message",
                    "expected_path": "after.paper_details.paper.arxiv_id",
                    "expected_value_json": "",
                    "normalize": "text",
                    "match": "equals_ci",
                    "min_count": 1,
                    "require_non_empty": True,
                    "field_matchers": [],
                }
            ],
            "frame_checks": [
                {
                    "name": "paper_record_stable",
                    "op": "value_stable",
                    "snapshot": "", "fields": [],
                    "paths": ["paper_details.paper.arxiv_id"],
                }
            ],
        }
        synth_wire_repaired = {
            **synth_wire,
            "frame_checks": [
                {**synth_wire["frame_checks"][0], "name": "paper_record_stable_fixed"}
            ],
        }
        base_runner = self._mock_runner(plan_r1, plan_r2, cat_use, synth_wire)

        def repair_aware_runner(instructions, state, payload, json_schema, out_dir, **kwargs):
            if "repair" in payload:
                return {"raw": synth_wire_repaired, "model": "mock", "usage": []}
            return base_runner(instructions, state, payload, json_schema, out_dir, **kwargs)

        return prompt, repair_aware_runner

    def test_browser_verification_triggers_one_repair_round(self):
        prompt, mock_fn = self._arxiv_repair_fixture()
        fail_receipt = {
            "ok": False,
            "errors": ["frame checks failed on unchanged live browser state: ['paper_record_stable']"],
            "snapshot_shapes": {"paper_details": {"type": "dict", "keys": {"paper": "dict"}}},
            "blocked_hosts": [],
        }
        pass_receipt = {
            "ok": True,
            "errors": [],
            "layer1_accepted": True,
            "derived_resolved": [],
            "snapshots_verified": ["paper_details"],
            "noop_frame_preserved": True,
            "noop_subtasks_completed": False,
            "public_state_clean": True,
        }
        seen_frame_checks: list[list[str]] = []

        def fake_verify(exp_dir, **kwargs):
            del kwargs
            disk_checks = json.loads((exp_dir / "checks.json").read_text(encoding="utf-8"))
            seen_frame_checks.append([c["name"] for c in disk_checks["frame_checks"]])
            return fail_receipt if len(seen_frame_checks) == 1 else pass_receipt

        with (
            mock.patch.object(propose, "run_codex_structured", side_effect=mock_fn),
            mock.patch.object(synthesize_checks, "run_codex_structured", side_effect=mock_fn),
            mock.patch.object(pipeline, "verify_experiment_on_browser", side_effect=fake_verify) as mock_bv,
            tempfile.TemporaryDirectory() as tmp,
        ):
            out_dir = Path(tmp) / "arxiv-repaired"
            res = pipeline.generate_task_artifacts(prompt=prompt, out_dir=out_dir, approve=True, verify_browser=True)
            self.assertEqual(mock_bv.call_count, 2)
            self.assertEqual(seen_frame_checks, [["paper_record_stable"], ["paper_record_stable_fixed"]])
            self.assertTrue(res["browser_verification"]["ok"])
            self.assertEqual(
                res["checks_proposal"]["browser_errors_repaired"],
                ["frame checks failed on unchanged live browser state: ['paper_record_stable']"],
            )
            disk_checks = json.loads((out_dir / "checks.json").read_text(encoding="utf-8"))
            disk_proposal = json.loads((out_dir / "checks.proposal.json").read_text(encoding="utf-8"))
            self.assertEqual(disk_checks, disk_proposal["checks"])
            self.assertTrue(disk_proposal["browser_verification"]["ok"])
            self.assertFalse(disk_proposal["prior_browser_verification"]["ok"])

    def test_browser_verification_failure_after_repair_keeps_files_in_sync(self):
        prompt, mock_fn = self._arxiv_repair_fixture()
        fail_receipt_1 = {
            "ok": False,
            "errors": ["frame checks failed on unchanged live browser state: ['paper_record_stable']"],
            "snapshot_shapes": {"paper_details": {"type": "dict", "keys": {"paper": "dict"}}},
            "blocked_hosts": [],
        }
        fail_receipt_2 = {
            "ok": False,
            "errors": ["frame checks failed on unchanged live browser state: ['paper_record_stable_fixed']"],
            "snapshot_shapes": {"paper_details": {"type": "dict", "keys": {"paper": "dict"}}},
            "blocked_hosts": [],
        }
        seen_frame_checks: list[list[str]] = []

        def fake_verify(exp_dir, **kwargs):
            del kwargs
            disk_checks = json.loads((exp_dir / "checks.json").read_text(encoding="utf-8"))
            seen_frame_checks.append([c["name"] for c in disk_checks["frame_checks"]])
            return fail_receipt_1 if len(seen_frame_checks) == 1 else fail_receipt_2

        with (
            mock.patch.object(propose, "run_codex_structured", side_effect=mock_fn),
            mock.patch.object(synthesize_checks, "run_codex_structured", side_effect=mock_fn),
            mock.patch.object(pipeline, "verify_experiment_on_browser", side_effect=fake_verify) as mock_bv,
            tempfile.TemporaryDirectory() as tmp,
        ):
            out_dir = Path(tmp) / "arxiv-still-failing"
            with self.assertRaises(RuntimeError):
                pipeline.generate_task_artifacts(prompt=prompt, out_dir=out_dir, approve=True, verify_browser=True)
            self.assertEqual(mock_bv.call_count, 2)
            self.assertEqual(seen_frame_checks, [["paper_record_stable"], ["paper_record_stable_fixed"]])
            disk_checks = json.loads((out_dir / "checks.json").read_text(encoding="utf-8"))
            disk_proposal = json.loads((out_dir / "checks.proposal.json").read_text(encoding="utf-8"))
            self.assertEqual(disk_checks, disk_proposal["checks"])
            self.assertEqual([c["name"] for c in disk_checks["frame_checks"]], ["paper_record_stable_fixed"])
            self.assertFalse(disk_proposal["prior_browser_verification"]["ok"])
            self.assertFalse(disk_proposal["browser_verification"]["ok"])


if __name__ == "__main__":
    unittest.main()
