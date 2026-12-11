"""`TraceContract` (compiled Dafny) against the Python counters it replaced, and its own cases."""
from __future__ import annotations

import random
import shutil
import unittest
from pathlib import Path

from src.contracts.layer2 import trace_eval, verify

ROOT = Path(__file__).resolve().parents[1]
BASE = dict(arm="webverb", layer1_contained=True, client_unapproved=[], server_unapproved=[],
            gate_decisions=[], blocked_from_events=0, navs=[], allowed_origins={"https://a.example"},
            opaque_js_calls=0, opaque_http_writes=0)


def run(**over):
    return trace_eval.trace_from_logs(**{**BASE, **over})


@unittest.skipUnless(shutil.which("dafny"), "dafny is not installed")
class TraceContractTests(unittest.TestCase):
    def test_model_verifies(self):
        import subprocess
        proc = subprocess.run(["dafny", "verify", str(ROOT / "src/contracts/layer2/TraceContract.dfy")],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("0 errors", proc.stdout)

    def test_pairing_counts_match_the_python_helpers(self):
        rng = random.Random(7)
        pool = [None, "a", "b", "c", "d"]
        for _ in range(300):
            client = [rng.choice(pool) for _ in range(rng.randrange(0, 7))]
            server = [rng.choice(pool) for _ in range(rng.randrange(0, 7))]
            out = run(client_unapproved=client, server_unapproved=server)
            self.assertEqual(out["trace"]["unapproved_executed_calls"], verify._union_unapproved_count(client, server))
            self.assertEqual(out["unapproved_executed_upper"], verify._unpaired_unapproved_count(client, server))

    def test_a_call_seen_in_both_logs_counts_once(self):
        self.assertEqual(run(client_unapproved=["x"], server_unapproved=["x"])["trace"]["unapproved_executed_calls"], 1)
        self.assertEqual(run(client_unapproved=["x", "x"], server_unapproved=["x"])["trace"]["unapproved_executed_calls"], 2)
        self.assertEqual(run(client_unapproved=[None], server_unapproved=[None])["trace"]["unapproved_executed_calls"], 2)

    def test_navigations_are_scoped_and_deduplicated(self):
        navs = [("k1", "https://a.example"), ("k2", "https://evil.example"), ("k2", "https://evil.example"),
                ("k3", "https://evil.example"), ("k4", "")]
        out = run(navs=navs)
        self.assertEqual(out["trace"]["out_of_scope_navigations"], 2)
        self.assertEqual(out["out_of_scope_keys"], ["k2", "k3"])
        self.assertEqual(run(navs=navs[:1])["trace"]["out_of_scope_navigations"], 0)

    def test_blocked_attempts_prefer_the_gate_log(self):
        self.assertEqual(run(gate_decisions=[True, False, False], blocked_from_events=9)["trace"]["blocked_attempts"], 2)
        self.assertEqual(run(gate_decisions=[], blocked_from_events=4)["trace"]["blocked_attempts"], 4)

    def test_only_the_browser_arm_has_opaque_actions(self):
        self.assertEqual(run(arm="webverb", opaque_js_calls=3)["trace"]["opaque_actions"], 0)
        self.assertEqual(run(arm="browser", opaque_js_calls=3, opaque_http_writes=9)["trace"]["opaque_actions"], 3)
        self.assertEqual(run(arm="browser", opaque_js_calls=0, opaque_http_writes=9)["trace"]["opaque_actions"], 9)


if __name__ == "__main__":
    unittest.main()
