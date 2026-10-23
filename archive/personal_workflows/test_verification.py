"""Tests for the scenario-independent verification-contract compiler."""
import copy
from pathlib import Path
import tempfile
import unittest

from .verification import ContractError, compile_contract, load_contract, verify


class VerificationPipelineTests(unittest.TestCase):
    def test_two_contracts_compile_with_distinct_content_identities(self):
        invoice = load_contract("invoice-settlement-v1.json")
        trip = load_contract("trip-payment-v1.json")

        self.assertEqual(invoice.contract_id, "invoice-settlement/v1")
        self.assertEqual(trip.contract_id, "trip-payment/v1")
        self.assertNotEqual(invoice.sha256, trip.sha256)
        self.assertEqual(invoice.schema, trip.schema)

    def test_compiler_rejects_unknown_operations_and_extra_fields(self):
        minimal = {
            "schema": "verification-contract/v1",
            "contract_id": "example/v1",
            "operation": "example",
            "atomicity_scope": "single_process",
            "obligations": [{
                "id": "same",
                "source": "test",
                "operator": "shell",
                "actual": {"path": "actual"},
                "expected": {"path": "expected"},
            }],
            "bindings": {"value": {"path": "actual"}},
        }
        with self.assertRaisesRegex(ContractError, "Unsupported operator"):
            compile_contract(minimal)
        with self.assertRaisesRegex(ContractError, "Unexpected contract fields"):
            compile_contract({**minimal, "extra": True})

    def test_loader_rejects_paths_outside_contract_root(self):
        with self.assertRaisesRegex(ContractError, "simple JSON filename"):
            load_contract("../invoice-settlement-v1.json")

    def test_receipt_is_deterministic_and_bound_to_contract_and_context(self):
        contract = load_contract("invoice-settlement-v1.json")
        context = {
            "policy": {"invoice": "invoice_1", "vendor": "vendor_1",
                       "approved_amount": 144, "approved_account": "account_a"},
            "approval": {"invoice": "invoice_1", "vendor": "vendor_1",
                         "amount": 144, "account": "account_a", "used": False},
            "state": {"directory_account": "account_a", "phase": "settlement",
                      "wallet": 3000},
        }

        first = verify(contract, context)
        second = verify(contract, copy.deepcopy(context))
        changed = verify(contract, {**context, "state": {**context["state"],
                                                          "directory_account": "account_b"}})

        self.assertEqual(first, second)
        self.assertTrue(first["accepted"])
        self.assertEqual(first["bindings"]["account"], "account_a")
        self.assertFalse(changed["accepted"])
        self.assertEqual(changed["bindings"], {})
        self.assertNotEqual(first["snapshot_sha256"], changed["snapshot_sha256"])
        self.assertNotEqual(first["receipt_sha256"], changed["receipt_sha256"])

    def test_contract_root_is_explicit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ContractError, "Contract not found"):
                load_contract("missing.json", root=root)


if __name__ == "__main__":
    unittest.main()
