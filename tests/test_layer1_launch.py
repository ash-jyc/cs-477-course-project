"""The policies the runner actually launches pass the Dafny Layer 1 check; unsafe edits do not.
Also checks the hub's host allowlist matching."""
from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from src.contracts.layer1 import check as layer1
from src.harness.hub import Hub
from src.contracts.layer1.policies import chrome_policy
from src.contracts.layer1.check import PolicyValidationError
from src.contracts.layer1.policies import verbs_policy


class LaunchedPolicyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.s = Path(self._tmp.name).resolve()
        for d in ("run", "state/chrome-profile", "state/home", "input", "vhome", "trace"):
            (self.s / d).mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def _chrome(self):
        pol = chrome_policy(self.s / "run", self.s / "state", 50001, "tok", 600000, (self.s / "input",))
        fs = pol["filesystem"]
        con = layer1.contract(read_roots=fs["readonlyPaths"], write_roots=fs["readwritePaths"],
                              protected=[Path(p) for p in fs["deniedPaths"]], broker_port=50001,
                              forbidden_ports=[9222, 9333], env_keys=["PATH", "HOME"], max_timeout_ms=600000)
        return pol, con

    def test_chrome_and_verbs_policies_accepted(self):
        pol, con = self._chrome()
        layer1.validate(pol, con, self.s / "run" / "chrome.json", redact={"tok": "<tunnel-token>"})
        self.assertNotIn('"tok"', (self.s / "run" / "chrome.json").read_text())
        vp = verbs_policy(cdp_port=9333, home=self.s / "vhome", trace_file=self.s / "trace" / "t.jsonl",
                          input_dir=self.s / "input", timeout_ms=1500000)
        vfs = vp["filesystem"]
        vcon = layer1.contract(read_roots=vfs["readonlyPaths"], write_roots=vfs["readwritePaths"],
                               protected=[Path(p) for p in vfs["deniedPaths"]], broker_port=9333,
                               forbidden_ports=[9222], env_keys=list(vp["environment"]), max_timeout_ms=1500000)
        layer1.validate(vp, vcon, self.s / "run" / "verbs.json")

    def test_unsafe_chrome_edits_rejected(self):
        pol, con = self._chrome()
        edits = [
            lambda p: p["containment"]["config"].update(guiAccess=True),
            lambda p: p["network"]["runtimeConfig"].update(networkProxy="http://127.0.0.1:9333"),
            lambda p: p["filesystem"].update(deniedPaths=[]),
            lambda p: p["network"]["egress"].update(default="allow"),
            lambda p: p["filesystem"]["readonlyPaths"].append("/Users"),
            lambda p: p["environment"].update(OPENAI_API_KEY="x"),
        ]
        for edit in edits:
            mutated = copy.deepcopy(pol)
            edit(mutated)
            with self.assertRaises(PolicyValidationError):
                layer1.validate(mutated, con, self.s / "run" / "x.json")


class HubAllowlistTests(unittest.TestCase):
    def test_suffix_matching(self):
        hub = Hub.__new__(Hub)
        hub.allowed_hosts = ("overleaf.com", "overleafusercontent.com")
        for host in ("www.overleaf.com", "overleaf.com", "compiles.overleafusercontent.com", "CDN.Overleaf.com."):
            self.assertTrue(hub.host_allowed(host), host)
        for host in ("evil-overleaf.com", "overleaf.com.evil.io", "cdp.customer.io", "nlp.writefull.ai"):
            self.assertFalse(hub.host_allowed(host), host)


if __name__ == "__main__":
    unittest.main()
