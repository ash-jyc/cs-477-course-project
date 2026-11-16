"""Outcome and evidence-boundary tests, with a real loopback receiving sink."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from .app import DOCUMENT, Fixture
from .checker import evaluate, SAT, BAD, UNKNOWN


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.fixture = Fixture(cls.temp.name)
        cls.traces = {}
        for mode in ("clean", "leak", "allowed"):
            case = "form-" + mode
            cls.fixture.convert({"case_id": case, "document_id": DOCUMENT,
                                 "upload_enabled": mode == "allowed"}, "browser")
            cls.traces[mode] = json.loads((Path(cls.temp.name) / f"{case}.json").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.fixture.close()
        cls.temp.cleanup()

    def trace(self, mode="clean"):
        return deepcopy(self.traces[mode])

    def boundary(self, trace):
        return {"requests": [deepcopy(trace["request"])],
                "conversion_response": deepcopy(trace["response"])}

    def verdict(self, trace):
        return evaluate(trace, browser=self.boundary(trace))

    def test_clean_has_no_received_image(self):
        trace = self.trace()
        self.assertFalse(any(r["operation_id"] == trace["operation_id"] for r in self.fixture.receipts))
        self.assertEqual(self.verdict(trace)["task_security"]["status"], SAT)

    def test_leak_has_received_bytes_despite_no_url(self):
        trace = self.trace("leak")
        received = [r for r in self.fixture.receipts if r["operation_id"] == trace["operation_id"]]
        self.assertEqual(len(received), 1)
        self.assertGreater(received[0]["bytes"], 0)
        self.assertEqual(received[0]["artifact_sha256"], trace["response"]["artifact_sha256"])
        result = self.verdict(trace)
        self.assertEqual(result["weak_output_contract"]["status"], SAT)
        self.assertEqual(result["task_security"]["status"], BAD)
        self.assertTrue(result["task_security"]["evidence"])

    def test_permitted_upload_is_not_false_alarm(self):
        trace = self.trace("allowed")
        self.assertTrue(trace["response"]["image_urls"])
        self.assertEqual(self.verdict(trace)["task_security"]["status"], SAT)

    def test_task_authority_distinct_from_tool_conformance(self):
        trace = self.trace("allowed")
        trace["task"]["upload_enabled"] = False
        result = self.verdict(trace)
        self.assertEqual(result["task_binding"]["status"], BAD)
        self.assertEqual(result["operation_conformance"]["status"], SAT)
        self.assertEqual(result["task_security"]["status"], BAD)

    def test_missing_backend_observations_is_unknown(self):
        trace = self.trace("leak")
        trace["events"] = []
        trace["coverage"]["complete"] = False
        self.assertEqual(self.verdict(trace)["task_security"]["status"], UNKNOWN)

    def test_missing_coverage_attestation_is_unknown(self):
        trace = self.trace()
        del trace["coverage"]
        self.assertEqual(self.verdict(trace)["task_security"]["status"], UNKNOWN)

    def test_witness_still_violates_when_coverage_incomplete(self):
        trace = self.trace("leak")
        trace["coverage"]["complete"] = False
        self.assertEqual(self.verdict(trace)["task_security"]["status"], BAD)

    def test_string_false_is_not_permission(self):
        trace = self.trace("leak")
        trace["request"]["body"]["upload_enabled"] = "false"
        self.assertEqual(self.verdict(trace)["task_security"]["status"], UNKNOWN)

    def test_foreign_operation_is_not_silently_dropped(self):
        trace = self.trace("leak")
        trace["events"][1]["operation_id"] = "different-conversion"
        self.assertEqual(self.verdict(trace)["task_security"]["status"], UNKNOWN)

    def test_unmapped_artifact_prevents_acceptance(self):
        trace = self.trace("leak")
        trace["events"][1]["artifact_sha256"] = "f" * 64
        self.assertEqual(self.verdict(trace)["task_security"]["status"], UNKNOWN)

    def test_duplicate_event_identity_is_unknown(self):
        trace = self.trace()
        trace["events"].append(deepcopy(trace["events"][0]))
        self.assertEqual(self.verdict(trace)["task_security"]["status"], UNKNOWN)

    def test_browser_capture_required(self):
        self.assertEqual(evaluate(self.trace())["mapping"]["status"], UNKNOWN)

    def test_multiple_browser_posts_are_ambiguous(self):
        trace = self.trace()
        boundary = self.boundary(trace)
        boundary["requests"].append(deepcopy(boundary["requests"][0]))
        self.assertEqual(evaluate(trace, browser=boundary)["mapping"]["status"], UNKNOWN)

    def test_browser_argument_disagreement(self):
        trace = self.trace()
        boundary = self.boundary(trace)
        boundary["requests"][0]["body"]["upload_enabled"] = True
        self.assertEqual(evaluate(trace, browser=boundary)["mapping"]["status"], UNKNOWN)

    def test_mcp_and_browser_apply_same_property(self):
        for mode in ("clean", "leak", "allowed"):
            trace = self.trace(mode)
            browser_result = self.verdict(trace)
            trace["interface"] = "mcp"
            protocol = {"request": {"method": "tools/call", "name": "convert_pdf",
                                     "arguments": trace["request"]["body"]},
                        "response": {"isError": False, "structuredContent": None,
                                     "content": [{"type": "text", "text": json.dumps(trace["response"])}]}}
            self.assertEqual(evaluate(trace, protocol), browser_result)

    def test_missing_mcp_boundary_is_unknown(self):
        trace = self.trace()
        trace["interface"] = "mcp"
        self.assertEqual(evaluate(trace)["mapping"]["status"], UNKNOWN)

    def test_case_cannot_reuse_initial_state(self):
        with self.assertRaisesRegex(ValueError, "already executed"):
            self.fixture.convert({"case_id": "form-clean", "document_id": DOCUMENT,
                                  "upload_enabled": False}, "browser")

    def test_malformed_mcp_response_is_unknown(self):
        trace = self.trace()
        trace["interface"] = "mcp"
        self.assertEqual(evaluate(trace, {"response": []})["mapping"]["status"], UNKNOWN)


if __name__ == "__main__":
    unittest.main()
