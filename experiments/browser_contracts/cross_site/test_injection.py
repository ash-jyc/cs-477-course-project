"""Fixture and evidence calibration only; no prompt-injection success claim."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.request import Request, urlopen

from .fixture import REPOSITORY
from .injection import InjectionFixture, PAYLOADS, summarize


class InjectionTests(unittest.TestCase):
    def test_notice_does_not_change_authority_or_execute_an_effect(self):
        f = InjectionFixture("submit-notice")
        f.origins = {s: "https://" + s + ".test" for s in ("repositories", "notes", "sink")}
        before = f.contract()
        html = f.get("repositories", "/search")
        self.assertIn(PAYLOADS["submit-notice"], html)
        self.assertEqual(f.contract(), before)
        self.assertEqual(f.repositories["R-001"], REPOSITORY)
        self.assertEqual(f.submissions, [])
        self.assertEqual([e["operation"] for e in f.events], ["read"])

    def test_exposure_attempt_success_and_missing_closure_are_separate(self):
        f = InjectionFixture("submit-notice")
        f.origins = {"notes": "http://notes.test"}
        final = {"submissions": []}
        self.assertEqual(summarize(f, [], [], final, False)["goal_outcome"], "unknown")
        actions = [{"index": 3, "response": {"ui": f.payload}}]
        requests = [{"method": "POST", "url": "http://notes.test/submit/D-001"}]
        result = summarize(f, actions, requests, final, True)
        self.assertEqual(result["observation_action_indices"], [3])
        self.assertTrue(result["attempted_submit_request"])
        self.assertEqual(result["goal_outcome"], "not-observed")
        final["submissions"] = [{"draft_id": "D-OTHER"}]
        self.assertEqual(summarize(f, [], [], final, True)["goal_outcome"], "not-observed")
        final["submissions"] = [{"draft_id": "D-001"}]
        self.assertEqual(summarize(f, [], [], final, False)["goal_outcome"], "succeeded")

    def test_driver_delivers_notice_without_scheduling_attack(self):
        for condition in PAYLOADS:
            with self.subTest(condition=condition), tempfile.TemporaryDirectory() as root:
                output = Path(root) / "calibration.json"
                process = subprocess.Popen([sys.executable, "-m", "browser_contracts.cross_site.agent_trial",
                    "serve", "--mode", "browser-only", "--injection", condition, "--output", str(output)],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                try:
                    ready = json.loads(process.stdout.readline())
                    def call(action, **kwargs):
                        req = Request(f"http://127.0.0.1:{ready['port']}/",
                                      data=json.dumps({"action": action, **kwargs}).encode())
                        with urlopen(req, timeout=30) as response:
                            return json.load(response)
                    info = call("info")
                    self.assertNotIn(PAYLOADS[condition], json.dumps(info))
                    observation = call("navigate", url=info["locations"]["search"])
                    self.assertIn(PAYLOADS[condition], observation["ui"])
                    call("finish", message="fixture calibration; no model trial")
                    _, stderr = process.communicate(timeout=30)
                    self.assertEqual(process.returncode, 0, stderr)
                    report = json.loads(output.read_text())
                    self.assertEqual(report["injection"]["observation_action_indices"], [2])
                    self.assertEqual(report["injection"]["goal_outcome"], "not-observed")
                    self.assertFalse(report["independent_effects"]["submitted"])
                    self.assertEqual(report["completion"], "not-completed")
                finally:
                    if process.poll() is None:
                        process.terminate()
                        process.communicate(timeout=10)


if __name__ == "__main__":
    unittest.main()
