"""Compiled Dafny policy validator regressions for Layer 1 (MXC containment)."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from .policy_verify import PolicyValidationError, verify_request
from .run import request_for, resource_contract_for


class DafnyPolicyValidatorTests(unittest.TestCase):
    def _fixture_pair(self, broker: str | None = "http://127.0.0.1:59037",
                      forbidden_ports: list[int] | None = None):
        base = Path(self._tmp.name).resolve()
        stage = base / "input"
        output = base / "output"
        protected = base / "protected"
        policy = base / "policy.json"
        for d in (stage, output, protected):
            d.mkdir(exist_ok=True)
        ports = [8080, 8081, 8082] if forbidden_ports is None else forbidden_ports
        req = request_for(stage, output, protected, policy, broker)
        contract = resource_contract_for(stage, output, protected, policy, broker, ports)
        return base, req, contract

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._tmp.cleanup()

    def test_accepts_smoke_and_broker_requests(self):
        for broker in (None, "http://127.0.0.1:59037"):
            with self.subTest(broker=broker):
                _, req, contract = self._fixture_pair(broker=broker)
                receipt = verify_request(req, contract)
                self.assertEqual(receipt["status"], "accepted")
                self.assertIn("0 errors", receipt["verification_output"])

    def test_rejects_omitted_seatbelt_config_default_nested_pty(self):
        _, req, contract = self._fixture_pair()
        req["containment"] = {"type": "seatbelt"}
        with self.assertRaisesRegex(PolicyValidationError, "nestedPty"):
            verify_request(req, contract)

    def test_rejects_explicit_nested_pty_and_seatbelt_escape_hatches(self):
        mutations = [
            {"nestedPty": True},
            {"guiAccess": True},
            {"keychainAccess": True},
            {"profileOverride": "(allow default)"},
            {"extraMachLookups": ["com.apple.pasteboard.1"]},
        ]
        for patch in mutations:
            with self.subTest(patch=patch):
                _, req, contract = self._fixture_pair()
                req["containment"]["config"].update(patch)
                with self.assertRaises(PolicyValidationError):
                    verify_request(req, contract)

    def test_rejects_network_bypass_and_port_collisions(self):
        _, req, contract = self._fixture_pair()
        bad_loopback = deepcopy(req)
        bad_loopback["network"]["ingress"]["hostLoopback"] = "allow"
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_loopback, contract)

        bad_egress = deepcopy(req)
        bad_egress["network"]["egress"]["default"] = "allow"
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_egress, contract)

        bad_allow = deepcopy(req)
        bad_allow["network"]["egress"]["allow"] = [{"to": [{"cidr": "127.0.0.1/32"}]}]
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_allow, contract)

        bad_proxy_host = deepcopy(req)
        bad_proxy_host["network"]["runtimeConfig"]["networkProxy"] = "http://localhost:59037"
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_proxy_host, contract)

        _, req_collision, contract_collision = self._fixture_pair(
            broker="http://127.0.0.1:8080", forbidden_ports=[8080, 8081]
        )
        with self.assertRaises(PolicyValidationError):
            verify_request(req_collision, contract_collision)

        # Smoke contract forbids any networkProxy
        _, smoke_req, smoke_contract = self._fixture_pair(broker=None)
        smoke_req["network"]["runtimeConfig"] = {"networkProxy": "http://127.0.0.1:59037"}
        with self.assertRaises(PolicyValidationError):
            verify_request(smoke_req, smoke_contract)

    def test_rejects_filesystem_overlap_traversal_and_sibling_mismatch(self):
        base, req, contract = self._fixture_pair()

        bad_rw_prot = deepcopy(req)
        bad_rw_prot["filesystem"]["readwritePaths"].append(str(base / "protected"))
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_rw_prot, contract)

        bad_rw_ro = deepcopy(req)
        bad_rw_ro["filesystem"]["readwritePaths"].append(str(base / "input"))
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_rw_ro, contract)

        missing_deny = deepcopy(req)
        missing_deny["filesystem"]["deniedPaths"] = [str(base / "policy.json")]
        with self.assertRaises(PolicyValidationError):
            verify_request(missing_deny, contract)

        bad_traversal = deepcopy(req)
        bad_traversal["filesystem"]["readwritePaths"] = [str(base / "output") + "/../protected"]
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_traversal, contract)

        bad_clear = deepcopy(req)
        bad_clear["filesystem"]["clearPolicyOnExit"] = False
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_clear, contract)

        # Sibling prefix must NOT be confused: /.../out vs /.../output
        sibling = base / "out"
        sibling.mkdir()
        sibling_contract = deepcopy(contract)
        sibling_contract["allowedWriteRoots"] = [str(sibling)]
        with self.assertRaises(PolicyValidationError):
            verify_request(req, sibling_contract)

    def test_rejects_env_ui_timeout_and_unmodeled_keys(self):
        _, req, contract = self._fixture_pair()

        bad_inherit = deepcopy(req)
        bad_inherit["inheritDefaultEnvironment"] = True
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_inherit, contract)

        bad_no_env = deepcopy(req)
        del bad_no_env["environment"]
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_no_env, contract)

        bad_secret_env = deepcopy(req)
        bad_secret_env["environment"]["OPENROUTER_API_KEY"] = "secret"
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_secret_env, contract)

        bad_ui = deepcopy(req)
        bad_ui["ui"]["disable"] = False
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_ui, contract)

        bad_clipboard = deepcopy(req)
        bad_clipboard["ui"]["clipboard"] = "read"
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_clipboard, contract)

        bad_inj = deepcopy(req)
        bad_inj["ui"]["allowInputInjection"] = True
        with self.assertRaises(PolicyValidationError):
            verify_request(bad_inj, contract)

        for timeout in (0, 20000):
            bad_to = deepcopy(req)
            bad_to["timeoutMs"] = timeout
            with self.assertRaises(PolicyValidationError):
                verify_request(bad_to, contract)

        bad_extra = deepcopy(req)
        bad_extra["runtimeConfig"] = {"networkProxy": "http://127.0.0.1:59037"}
        with self.assertRaisesRegex(PolicyValidationError, "unmodeled keys"):
            verify_request(bad_extra, contract)


if __name__ == "__main__":
    unittest.main()
