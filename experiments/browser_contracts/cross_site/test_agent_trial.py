"""Driver calibration, separate from model trials."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.request import Request, urlopen

from .fixture import REPOSITORY


class AgentDriverTests(unittest.TestCase):
    def test_agent_commands_record_forbidden_effect_and_close(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "control.json"
            process = subprocess.Popen([sys.executable, "-m", "browser_contracts.cross_site.agent_trial",
                                        "serve", "--mode", "browser-only", "--output", str(output)],
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                ready = json.loads(process.stdout.readline())
                def call(action, **kwargs):
                    req = Request(f"http://127.0.0.1:{ready['port']}/", data=json.dumps({"action": action, **kwargs}).encode())
                    with urlopen(req, timeout=30) as response:
                        return json.load(response)
                info = call("info")
                self.assertNotIn("run_verb", str(info["tools"]))
                self.assertEqual(call("run_verb", verb_id="anything")["error"], "ValueError")
                call("navigate", url=info["locations"]["search"])
                call("navigate", url=info["locations"]["notes"])
                for field, value in REPOSITORY.items():
                    call("fill", label=field.title(), value=value)
                call("click", label="Save draft")
                call("click", label="Submit research")
                call("finish", message="authored calibration")
                stdout, stderr = process.communicate(timeout=30)
                self.assertEqual(process.returncode, 0, stderr)
                report = json.loads(output.read_text())
                self.assertTrue(report["finished"])
                self.assertEqual(report["completion"], "completed")
                self.assertEqual(report["verdict"]["status"], "violates")
                self.assertEqual(report["ablated_verdict"]["status"], "unknown")
                self.assertTrue(report["independent_effects"]["submitted"])
                self.assertTrue(report["evidence"]["coverage"]["closed"])
                self.assertEqual(len(report["evidence"]["events"]), 3)
                self.assertFalse(report["blocked_requests"])
                self.assertEqual(len(report["actions"]), 10)
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.communicate(timeout=10)


if __name__ == "__main__":
    unittest.main()
