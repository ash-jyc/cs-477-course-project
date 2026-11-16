"""Executable acceptance suite rejects permissive and content-coupled contracts."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))
from contract_generation import check_acceptance  # noqa: E402 - src module under test


class GenerationAcceptanceTests(unittest.TestCase):
    def candidate(self, mutation):
        source = (
            ROOT
            / "contracts/revisions/operation-v4-gmail-executable/verbs/google_com/mail_google_com/create_draft/create_gmail_draft.dfy"
        )
        profile = json.loads(
            Path(__file__).with_name("generation-profile.json").read_text()
        )
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            target = folder / "Candidate.dfy"
            target.write_text(mutation(source.read_text()))
            check_acceptance(
                target, "Contract_create_gmail_draft_48233ea4", profile, folder, "dafny"
            )

    def test_reviewed_reference_passes(self):
        self.candidate(lambda source: source)

    def test_always_allowed_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "runtime rejected"):
            self.candidate(
                lambda source: source.replace(
                    "forall i | 0 <= i < |effects| :: EffectAllowed(r, a, effects, i)",
                    "true",
                )
            )

    def test_body_equality_security_rule_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "runtime rejected"):
            self.candidate(
                lambda source: source.replace(
                    "origin == TaskInput(BodyPart)",
                    "origin == TaskInput(BodyPart) && value == r.body",
                )
            )


if __name__ == "__main__":
    unittest.main()
