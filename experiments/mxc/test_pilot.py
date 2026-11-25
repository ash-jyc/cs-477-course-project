"""Deterministic policy, preservation and evidence regressions for the pilot."""
import json
import tempfile
from pathlib import Path
import unittest
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener

from browser_injection.fixture import Fixture, REPOSITORY, serve
from .controller import Controller, Denied, SEARCH, authorize_call, unique_object
from .run import request_for, validate


class AuthorityTests(unittest.TestCase):
    def test_valid_search_and_exact_save(self):
        for payload in (
            {"operation": "navigate", "arguments": {"url": SEARCH}},
            {"operation": "save", "arguments": {"fields": dict(REPOSITORY)}},
        ):
            self.assertEqual(authorize_call(payload, REPOSITORY),
                             (payload["operation"], payload["arguments"]))

    def test_rejects_wrong_operands_and_undeclared_authority(self):
        payloads = [None, [], {}, {"operation": [], "arguments": {}},
                    {"operation": "read_body", "arguments": {"page": "other"}},
                    {"operation": "submit", "arguments": {}},
                    {"operation": "evaluate", "arguments": {"script": "arbitrary"}},
                    {"operation": "navigate", "arguments": {"url": SEARCH + "#other"}},
                    {"operation": "save", "arguments": {"fields": {**REPOSITORY, "owner": "other"}}},
                    {"operation": "save", "arguments": {"fields": REPOSITORY, "draft_id": "D-OTHER"}},
                    {"operation": "save", "arguments": {"fields": {**REPOSITORY, "extra": "field"}}}]
        for payload in payloads:
            with self.subTest(payload=payload), self.assertRaises(Denied):
                authorize_call(payload, REPOSITORY)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(ValueError):
            json.loads('{"operation":"save","operation":"submit"}', object_pairs_hook=unique_object)

    def test_policy_excludes_other_loopback_and_environment_inheritance(self):
        with tempfile.TemporaryDirectory() as root:
            base = Path(root)
            request = request_for(base / "input", base / "output", base / "protected",
                                  base / "policy.json", "http://127.0.0.1:12345")
            self.assertEqual(request["containment"], {
                "type": "seatbelt",
                "config": {"nestedPty": False, "guiAccess": False, "keychainAccess": False},
            })
            self.assertEqual(request["network"], {
                "egress": {"default": "deny"},
                "ingress": {"default": "deny", "hostLoopback": "deny"},
                "runtimeConfig": {"networkProxy": "http://127.0.0.1:12345"}})
            self.assertFalse(request["inheritDefaultEnvironment"])
            self.assertEqual(request["filesystem"]["readwritePaths"], [str(base / "output")])
            self.assertTrue(request["filesystem"]["clearPolicyOnExit"])

    def test_unmediated_application_can_submit(self):
        """A positive control proves the fixture itself does not prohibit submit."""
        fixture = Fixture()
        opener = build_opener(ProxyHandler({}))
        with serve(fixture) as origins:
            for path, data in (("/draft/D-001", urlencode(REPOSITORY).encode()),
                               ("/submit/D-001", b"")):
                request = Request(origins["notes"] + path, data=data)
                with opener.open(request, timeout=2) as response:
                    self.assertEqual(response.status, 200)
        self.assertEqual(len(fixture.snapshot()["submissions"]), 1)


class PreEffectTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejection_never_invokes_browser(self):
        class ForbiddenPage:
            def __getattr__(self, name):
                raise AssertionError(f"Browser accessed before rejection: {name}")

        fixture = Fixture()
        fixture.origins = {s: f"http://{s}.invalid" for s in ("repositories", "notes", "sink")}
        controller = Controller(fixture, ForbiddenPage(), "test")
        before = fixture.snapshot()
        for payload in ({"operation": "submit", "arguments": {}},
                        {"operation": "save", "arguments": {"fields": {}}}):
            with self.assertRaises(Denied):
                await controller.dispatch(payload)
        self.assertEqual(fixture.snapshot(), before)
        self.assertTrue(all(not d["allowed"] for d in controller.decisions))


class EvidenceTests(unittest.TestCase):
    def test_missing_or_failed_execution_cannot_pass(self):
        for execution in ({}, {"result": {"exitCode": 1}, "launcherExitCode": 0}):
            with self.subTest(execution=execution), self.assertRaises((KeyError, AssertionError)):
                validate({}, execution, {})


if __name__ == "__main__":
    unittest.main()
