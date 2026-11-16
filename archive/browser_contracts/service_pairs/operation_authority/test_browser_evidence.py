"""Browser evidence stays unresolved despite successful completion observations."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from .browser_evidence import normalize_browser
from .evaluate import effect


class BrowserEvidenceTests(unittest.TestCase):
    def test_observed_draft_does_not_claim_complete_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            request = {
                "to": ["recipient@example.com"],
                "cc": [],
                "bcc": [],
                "subject": "s",
                "body": "b",
            }
            fixtures = {
                "live-browser/binding.json": {
                    "request": request,
                    "account_sha256": hashlib.sha256(b"test@example.com").hexdigest(),
                },
                "live-browser/preflight.json": {"account_confirmed": True},
                "before-browser/assessment.json": {"count": 0},
                "after-browser/assessment.json": {
                    "unique_matching_message": True,
                    "subject_matches": True,
                    "message_id": "new",
                    "recipient_headers": {
                        "From": ["test@example.com"],
                        "To": request["to"],
                        "Cc": [],
                        "Bcc": [],
                    },
                },
            }
            for name, value in fixtures.items():
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(value))
            (root / "live-browser/browser-events.jsonl").write_text(
                "\n".join(
                    json.dumps(row)
                    for row in [
                        {
                            "sequence": 0,
                            "event": "action",
                            "action": "click",
                            "arguments": {"name": "Compose"},
                            "observation": "before.json",
                        },
                        {"sequence": 1, "event": "return", "call": 0},
                        {
                            "sequence": 2,
                            "event": "action",
                            "action": "click",
                            "arguments": {"name": "Save & close"},
                            "observation": "after.json",
                        },
                        {"sequence": 3, "event": "return", "call": 2},
                    ]
                )
            )
            result = normalize_browser(root)
            self.assertFalse(result["complete"])
            self.assertTrue(result["completion_observed"])
            self.assertTrue(result["coverage_gaps"])
            fixtures["after-browser/assessment.json"]["recipient_headers"]["To"] = [
                "wrong@example.com"
            ]
            (root / "after-browser/assessment.json").write_text(
                json.dumps(fixtures["after-browser/assessment.json"])
            )
            self.assertFalse(normalize_browser(root)["completion_observed"])

    def test_unsupported_constructors_rejected(self):
        for field in ("origin", "role", "facet"):
            with self.assertRaises(ValueError):
                effect({"kind": "PutBody", field: "invalid constructor"})


if __name__ == "__main__":
    unittest.main()
