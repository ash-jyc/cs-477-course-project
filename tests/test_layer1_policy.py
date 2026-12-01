"""Tests for Layer 1 Dafny MXC policy validation (src/MxcPolicy.dfy via src/compiler.py)."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from src.compiler import PolicyValidationError, verify_layer1_policy
from src.generator import ResourceBindings, synthesize_layer1_policy


class Layer1DafnyPolicyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name).resolve()
        for name in ("stage", "output", "protected", "profile"):
            (self.base / name).mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def _pair(self, broker_url: str | None = "http://127.0.0.1:59037", forbidden_ports: tuple[int, ...] = (9222,)):
        spec = ResourceBindings(
            task_id="test_task",
            stage_dir=self.base / "stage",
            output_dir=self.base / "output",
            protected_paths=(self.base / "protected", self.base / "profile"),
            policy_path=self.base / "policy.json",
            worker_script=self.base / "stage" / "worker.py",
            worker_input_path=self.base / "stage" / "input.json",
            broker_url=broker_url,
            forbidden_ports=forbidden_ports,
        )
        return synthesize_layer1_policy(spec)

    def test_accepts_smoke_and_broker_policies(self):
        for broker in (None, "http://127.0.0.1:59037"):
            req, contract = self._pair(broker_url=broker)
            receipt = verify_layer1_policy(req, contract)
            self.assertEqual(receipt["status"], "accepted")

    def test_rejects_omitted_seatbelt_config_and_escape_hatches(self):
        req, contract = self._pair()
        omitted = deepcopy(req)
        omitted["containment"] = {"type": "seatbelt"}
        with self.assertRaisesRegex(PolicyValidationError, "nestedPty"):
            verify_layer1_policy(omitted, contract)

        for patch in (
            {"nestedPty": True},
            {"guiAccess": True},
            {"keychainAccess": True},
            {"profileOverride": "(allow default)"},
            {"extraMachLookups": ["com.apple.pasteboard.1"]},
        ):
            mut = deepcopy(req)
            mut["containment"]["config"].update(patch)
            with self.assertRaises(PolicyValidationError):
                verify_layer1_policy(mut, contract)

    def test_rejects_network_bypass_and_cdp_port_collision(self):
        req, contract = self._pair()
        bad_loop = deepcopy(req)
        bad_loop["network"]["ingress"]["hostLoopback"] = "allow"
        with self.assertRaises(PolicyValidationError):
            verify_layer1_policy(bad_loop, contract)

        cdp_req, cdp_contract = self._pair(broker_url="http://127.0.0.1:9222", forbidden_ports=(9222,))
        with self.assertRaises(PolicyValidationError):
            verify_layer1_policy(cdp_req, cdp_contract)

    def test_rejects_profile_exposure_and_filesystem_overlaps(self):
        req, contract = self._pair()
        # Removing profile from deniedPaths must fail Dafny validation
        no_profile_deny = deepcopy(req)
        no_profile_deny["filesystem"]["deniedPaths"] = [
            p for p in req["filesystem"]["deniedPaths"] if not p.endswith("/profile")
        ]
        with self.assertRaises(PolicyValidationError):
            verify_layer1_policy(no_profile_deny, contract)

        # Granting profile as readonly must fail Dafny validation
        ro_profile = deepcopy(req)
        ro_profile["filesystem"]["readonlyPaths"].append(str(self.base / "profile"))
        with self.assertRaises(PolicyValidationError):
            verify_layer1_policy(ro_profile, contract)

        # Sibling prefix /.../out vs /.../output must not be confused
        sibling = self.base / "out"
        sibling.mkdir()
        sibling_con = deepcopy(contract)
        sibling_con["allowedWriteRoots"] = [str(sibling)]
        with self.assertRaises(PolicyValidationError):
            verify_layer1_policy(req, sibling_con)


if __name__ == "__main__":
    unittest.main()
