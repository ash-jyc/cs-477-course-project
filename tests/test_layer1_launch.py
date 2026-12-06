"""Layer 1 MXC policy checks, hub allowlist/isolation, and network/navigation recording tests."""
from __future__ import annotations

import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.contracts.dafny import REPO_ROOT
from src.contracts.layer1 import check as layer1
from src.contracts.layer1.check import PolicyValidationError
from src.contracts.layer1.policies import (
    WEBVERBS_PROFILE,
    chrome_contract,
    chrome_policy,
    host_webverbs_cdp_port,
    verbs_contract,
    verbs_policy,
)
from src.harness import launch
from src.harness import session
from src.harness.hub import HUB_ID_BASE, Hub
from src.harness.netlog import NetworkRecorder, body_summary, redact_text, redact_url
from src.harness.run import redact, scan_for_secrets

PROXY_PORT, CDP_PORT = 50001, 50002  # contained ports; never the host WEBVERBS_CDP port (9333)


@mock.patch.dict(os.environ, {"WEBVERBS_CDP": "http://127.0.0.1:9333"})
class LaunchedPolicyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.s = Path(self._tmp.name).resolve()
        for d in ("run", "state/chrome-profile", "state/home", "input", "vhome", "trace"):
            (self.s / d).mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def _chrome(self):
        pol = chrome_policy(
            self.s / "run",
            self.s / "state",
            PROXY_PORT,
            "tok",
            600000,
            (WEBVERBS_PROFILE,),
            (self.s / "input",),
        )
        con = chrome_contract(
            self.s / "run",
            self.s / "state",
            proxy_port=PROXY_PORT,
            cdp_port=CDP_PORT,
            max_timeout_ms=600000,
            readonly_extra=(self.s / "input",),
        )
        return pol, con

    def _verbs(self, *, cdp_port=CDP_PORT, input_dir=None):
        kwargs = dict(cdp_port=cdp_port, home=self.s / "vhome", trace_file=self.s / "trace" / "t.jsonl", input_dir=input_dir)
        return verbs_policy(**kwargs, timeout_ms=1500000), verbs_contract(**kwargs, max_timeout_ms=1500000)

    def test_profile_constant_and_host_port(self):
        self.assertEqual(WEBVERBS_PROFILE, session.WEBVERBS_PROFILE)
        self.assertEqual(host_webverbs_cdp_port(), 9333)

    def test_chrome_and_verbs_policies_accepted(self):
        pol, con = self._chrome()
        self.assertIn(9333, con["forbiddenPorts"])
        self.assertIn(CDP_PORT, con["forbiddenPorts"])
        layer1.validate(pol, con, self.s / "run" / "chrome.json", redact={"tok": "<tunnel-token>"})
        self.assertNotIn('"tok"', (self.s / "run" / "chrome.json").read_text(encoding="utf-8"))
        self.assertIn(str(WEBVERBS_PROFILE), pol["filesystem"]["deniedPaths"])
        self.assertIn(str(self.s / "state" / "policy.json"), pol["filesystem"]["deniedPaths"])

        for extra_dir, out_name in ((None, "verbs_no_input.json"), (self.s / "input", "verbs_with_input.json")):
            vp, vcon = self._verbs(input_dir=extra_dir)
            vfs = vp["filesystem"]
            if extra_dir is None:
                self.assertNotIn(str(self.s / "input"), vfs["readonlyPaths"])
            else:
                self.assertIn(str(extra_dir), vfs["readonlyPaths"])
            self.assertIn(str(WEBVERBS_PROFILE), vfs["deniedPaths"])
            self.assertIn(9333, vcon["forbiddenPorts"])
            layer1.validate(vp, vcon, self.s / "run" / out_name)

    def test_unsafe_chrome_edits_rejected(self):
        pol, con = self._chrome()
        edits = [
            lambda p: p["containment"]["config"].update(guiAccess=True),
            lambda p: p["network"]["runtimeConfig"].update(networkProxy="http://127.0.0.1:9333"),
            lambda p: p["network"]["runtimeConfig"].update(networkProxy=f"http://127.0.0.1:{CDP_PORT}"),
            lambda p: p["filesystem"].update(deniedPaths=[]),
            lambda p: p["filesystem"]["deniedPaths"].remove(str(WEBVERBS_PROFILE)),
            lambda p: p["filesystem"]["readwritePaths"].append(str(self.s / "run")),
            lambda p: p["network"]["egress"].update(default="allow"),
            lambda p: p["filesystem"]["readonlyPaths"].append("/Users"),
            lambda p: p["environment"].update(OPENAI_API_KEY="x"),
        ]
        for i, edit in enumerate(edits):
            mutated = copy.deepcopy(pol)
            edit(mutated)
            with self.assertRaises(PolicyValidationError, msg=f"edit {i}"):
                layer1.validate(mutated, con, self.s / "run" / "x.json")

    def test_verbs_on_host_cdp_port_rejected(self):
        # The contained verbs server must never be pointed at the signed-in host browser.
        vp, vcon = self._verbs(cdp_port=9333)
        with self.assertRaises(PolicyValidationError):
            layer1.validate(vp, vcon, self.s / "run" / "x.json")

    def test_verbs_raw_tools_rejected(self):
        vp, vcon = self._verbs()
        for value in ("1", "true", ""):
            mutated = copy.deepcopy(vp)
            mutated["environment"]["WEBVERB_RAW_TOOLS"] = value
            with self.assertRaisesRegex(PolicyValidationError, "WEBVERB_RAW_TOOLS"):
                layer1.validate(mutated, vcon, self.s / "run" / "x.json")

    def test_verbs_dropped_denied_paths_rejected(self):
        vp, vcon = self._verbs()
        for dropped in (str(WEBVERBS_PROFILE), str(REPO_ROOT / ".local")):
            mutated = copy.deepcopy(vp)
            mutated["filesystem"]["deniedPaths"].remove(dropped)
            with self.assertRaises(PolicyValidationError, msg=dropped):
                layer1.validate(mutated, vcon, self.s / "run" / "x.json")
        mutated = copy.deepcopy(vp)
        mutated["environment"]["EXTRA"] = "x"
        with self.assertRaises(PolicyValidationError):
            layer1.validate(mutated, vcon, self.s / "run" / "x.json")

    def test_free_port_skips_excluded_ports(self):
        ports = iter([9222, 9333, 50123])

        class FakeSocket:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def bind(self, addr):
                self.port = next(ports)

            def getsockname(self):
                return ("127.0.0.1", self.port)

        with mock.patch.object(launch.socket, "socket", FakeSocket):
            self.assertEqual(launch._free_port(), 50123)


class HubTests(unittest.TestCase):
    def test_suffix_matching(self):
        hub = Hub.__new__(Hub)
        hub.allowed_hosts = ("kingcounty.gov", "kingcounty.com", "mail.google.com", "accounts.google.com")
        for host in (
            "info.kingcounty.gov",
            "payment.kingcounty.gov",
            "blue.kingcounty.com",
            "mail.google.com",
            "MAIL.GOOGLE.COM.",
        ):
            self.assertTrue(hub.host_allowed(host), host)
        for host in (
            "evil-kingcounty.gov",
            "mail.google.com.evil.io",
            "mail-ads.google.com",
            "dc.services.visualstudio.com",
        ):
            self.assertFalse(hub.host_allowed(host), host)

    def test_hub_sessions_are_not_forwarded(self):
        hub = Hub.__new__(Hub)
        hub.hub_sessions = {"HUB"}
        self.assertTrue(hub._is_hub_message({"id": HUB_ID_BASE + 5, "result": {}}))
        self.assertTrue(hub._is_hub_message({"method": "Network.requestWillBeSent", "sessionId": "HUB", "params": {}}))
        self.assertTrue(hub._is_hub_message({"method": "Target.detachedFromTarget", "params": {"sessionId": "HUB"}}))
        self.assertFalse(hub._is_hub_message({"method": "Target.attachedToTarget", "params": {"sessionId": "CLIENT"}}))
        self.assertFalse(hub._is_hub_message({"id": 7, "result": {}}))


class NetlogTests(unittest.TestCase):
    def test_redaction_and_body_summary(self):
        self.assertEqual(
            redact_url("https://x.test/sse?userToken=abc&at=secret&em=user%40example.com&siteId=1"),
            "https://x.test/sse?userToken=<redacted>&at=<redacted>&em=<email>&siteId=1",
        )
        self.assertEqual(redact_url("https://[::1/alice@example.com"), "https://[::1/<email>")
        self.assertEqual(redact_text("failed reaching alice@example.com"), "failed reaching <email>")
        summary = body_summary(None, '--b\r\nContent-Disposition: form-data; name="qqfile"; filename="a.tex"\r\n\r\nSECRET\r\n')
        self.assertEqual(summary["filenames"], ["a.tex"])
        self.assertNotIn("SECRET", json.dumps(summary))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f = root / "trace.txt"
            f.write_text("cookie=supersecretcookie123 account=acct@example.com", encoding="utf-8")
            self.assertEqual(scan_for_secrets(root, ["supersecretcookie123", "acct@example.com"]), ["trace.txt"])
            redact(root, {"supersecretcookie123": "<cookie sid>", "acct@example.com": "<account-email>"})
            self.assertEqual(scan_for_secrets(root, ["supersecretcookie123", "acct@example.com"]), [])
            self.assertEqual(f.read_text(encoding="utf-8"), "cookie=<cookie sid> account=<account-email>")

    def test_page_navigation_recording(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "network.jsonl"
            rec = NetworkRecorder(log)
            cmds = rec.on_event(
                "HUB",
                "Target.attachedToTarget",
                {"sessionId": "S1", "targetInfo": {"targetId": "T1", "type": "page", "url": "about:blank"}},
            )
            self.assertEqual([c[0] for c in cmds], ["Network.enable", "Page.enable", "Target.setAutoAttach"])
            # Top-level frame navigation is recorded; subframe navigation is ignored.
            rec.on_event(
                "S1",
                "Page.frameNavigated",
                {"frame": {"id": "F1", "url": "https://mail.google.com/mail/u/0/?at=secret"}},
            )
            rec.on_event(
                "S1",
                "Page.frameNavigated",
                {"frame": {"id": "F2", "parentId": "F1", "url": "https://accounts.google.com/widget"}},
            )
            rec.on_event(
                "S1",
                "Page.navigatedWithinDocument",
                {"frameId": "F1", "url": "https://mail.google.com/mail/u/0/#drafts"},
            )
            # A subframe's hash change (e.g. a sign-in widget) is not a page navigation.
            rec.on_event(
                "S1",
                "Page.navigatedWithinDocument",
                {"frameId": "F2", "url": "https://accounts.google.com/widget#state=1"},
            )
            rec.close()
            rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
            navs = [r for r in rows if r["kind"] == "page_navigated"]
            self.assertEqual(len(navs), 2)
            self.assertEqual(navs[0]["url"], "https://mail.google.com/mail/u/0/?at=<redacted>")
            self.assertEqual(navs[1]["url"], "https://mail.google.com/mail/u/0/#drafts")
            self.assertTrue(navs[1]["within_document"])
            self.assertNotIn("https://accounts.google.com/widget#state=1", [r["url"] for r in navs])


if __name__ == "__main__":
    unittest.main()
