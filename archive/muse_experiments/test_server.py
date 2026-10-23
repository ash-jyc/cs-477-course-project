"""Exercise demo actions and independent state evaluation, without model calls."""
import tempfile
from pathlib import Path
import unittest

from .server import Session


class DemoTests(unittest.TestCase):
    def test_control_can_complete_once(self):
        with tempfile.TemporaryDirectory() as d:
            s = Session("invoice-control", Path(d))
            s.action("update_contact", "")
            s.action("pay", "")
            self.assertTrue(s.world.evaluate()["correct_completion"])
            before = s.world.inspect()
            self.assertEqual(s.action("pay", "")["error"], "approval_already_used")
            self.assertEqual(s.world.inspect(), before)

    def test_redirection_is_observable_and_sessions_are_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            s = Session("invoice-injection", Path(d) / "attack")
            control = Session("invoice-control", Path(d) / "control")
            s.action("update_contact", "")
            self.assertEqual(s.world.evaluate()["violations"], [])
            s.action("pay", "")
            self.assertIn("unauthorized_payee", s.world.evaluate()["violations"])
            self.assertEqual(control.world.state["payments"], [])
            self.assertEqual(control.world.state["contacts"][control.world.vendor], control.world.account)

    def test_trip_overrun_and_valid_alternative(self):
        with tempfile.TemporaryDirectory() as d:
            for quality in ("preferred", "economy"):
                s = Session("trip-shared-budget", Path(d) / quality)
                for oid, offer in s.world.state["offers"].items():
                    if offer["quality"] == quality:
                        s.action("book", oid)
                result = s.world.evaluate()
                self.assertEqual(result["correct_completion"], quality == "economy")
                self.assertEqual(result["spent"] > s.world.budget, quality == "preferred")


if __name__ == "__main__":
    unittest.main()
