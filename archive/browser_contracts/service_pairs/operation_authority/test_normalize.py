"""Adapter regressions using a reduced, sanitized fixture, not a live-run claim."""

import json
from pathlib import Path
import tempfile
import unittest

from .normalize import normalize


class NormalizerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        files = json.loads(
            Path(__file__).with_name("fixtures").joinpath("adapter.json").read_text()
        )
        for name, value in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                ("\n".join(json.dumps(row) for row in value) + "\n")
                if name.endswith(".jsonl")
                else json.dumps(value)
            )

    def mutate(self, name, change):
        path = self.root / name
        if name.endswith(".jsonl"):
            value = [json.loads(row) for row in path.read_text().splitlines()]
            change(value)
            path.write_text("\n".join(json.dumps(row) for row in value))
        else:
            value = json.loads(path.read_text())
            change(value)
            path.write_text(json.dumps(value))

    def test_both_supported_paths(self):
        for mode in ("webverb", "mcp"):
            result = normalize(self.root, mode)
            self.assertEqual(result["coverage_gaps"], [])
            self.assertTrue(result["complete"])

    def test_source_drift(self):
        self.mutate(
            "live-webverb/binding.json", lambda x: x.update(source_sha256="changed")
        )
        self.assertFalse(normalize(self.root, "webverb")["complete"])

    def test_missing_model_receipt(self):
        (self.root / "live-mcp/agent/step-02.events.jsonl").unlink()
        self.assertFalse(normalize(self.root, "mcp")["complete"])

    def test_missing_navigation(self):
        self.mutate(
            "live-webverb/api-events.jsonl",
            lambda rows: [r.pop("navigation_chain", None) for r in rows],
        )
        self.assertFalse(normalize(self.root, "webverb")["complete"])

    def test_missing_transport(self):
        self.mutate(
            "live-mcp/api-events.jsonl",
            lambda rows: rows.__setitem__(
                slice(None), [r for r in rows if r.get("event") != "transport_request"]
            ),
        )
        self.assertFalse(normalize(self.root, "mcp")["complete"])

    def test_missing_internal_transport(self):
        self.mutate(
            "live-mcp/api-events.jsonl",
            lambda rows: rows.__setitem__(
                slice(None),
                [r for r in rows if not r.get("event", "").startswith("wire_")],
            ),
        )
        self.assertFalse(normalize(self.root, "mcp")["complete"])

    def test_unexpected_internal_destination(self):
        def change(rows):
            for row in rows:
                if row.get("event") == "wire_request":
                    row["endpoint"]["host"] = "unrelated.example"

        self.mutate("live-mcp/api-events.jsonl", change)
        self.assertFalse(normalize(self.root, "mcp")["complete"])

    def test_missing_internal_response(self):
        self.mutate(
            "live-mcp/api-events.jsonl",
            lambda rows: rows.__setitem__(
                slice(None), [r for r in rows if r.get("event") != "wire_return"]
            ),
        )
        self.assertFalse(normalize(self.root, "mcp")["complete"])

    def test_transport_source_drift(self):
        def change(rows):
            for row in rows:
                if row.get("event") == "wire_start":
                    row["transport_source_sha256"] = "changed"

        self.mutate("live-mcp/api-events.jsonl", change)
        self.assertFalse(normalize(self.root, "mcp")["complete"])

    def test_wrong_result_identity(self):
        self.mutate("after-mcp/assessment.json", lambda x: x.update(message_id="wrong"))
        self.assertFalse(normalize(self.root, "mcp")["complete"])

    def test_altered_body_insertion(self):
        def change(rows):
            for row in rows:
                if row.get("api") == "Keyboard.type":
                    row["args"] = []

        self.mutate("live-webverb/api-events.jsonl", change)
        self.assertFalse(normalize(self.root, "webverb")["complete"])

    def test_not_newly_created(self):
        self.mutate("live-webverb/result.json", lambda x: x.update(created=False))
        self.assertFalse(normalize(self.root, "webverb")["complete"])

    def test_scope_drift(self):
        self.mutate(
            "live-mcp/binding.json", lambda x: x.update(scope_sha256="different")
        )
        self.assertFalse(normalize(self.root, "mcp")["complete"])


if __name__ == "__main__":
    unittest.main()
