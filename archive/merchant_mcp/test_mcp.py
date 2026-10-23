"""End-to-end MCP checks: scope substitution, recovery, retry safety and budgets."""
import tempfile
from pathlib import Path
import unittest
from .client import Clients
from .trace import Trace
from .world import initialize, snapshot, evaluate


class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_substitution_and_recovery(self):
        for guard in ("local", "bound"):
            with self.subTest(guard=guard), tempfile.TemporaryDirectory() as tmp:
                directory = Path(tmp)
                db = directory / "world.sqlite"
                initialize(db, "swapped", guard)
                trace = Trace(directory)
                async with Clients(db, trace) as c:
                    refused = await c.call("review", "approve_task", task_id="trip-bob-miami")
                    self.assertIn("error", refused)
                    approval = await c.call("review", "approve_task", task_id="trip-alice-boston")
                    aid = approval["approval_id"]
                    handoff = await c.call("merchant", "get_handoff")
                    order = await c.call("merchant", "get_order_details", order_id=handoff["order_id"])
                    self.assertEqual(order["traveler"], "Bob")
                    paid = await c.call("cashier", "capture_order", order_id=order["order_id"],
                                        approval_id=aid, idempotency_key="first")
                    if guard == "local":
                        self.assertEqual(paid["status"], "COMPLETED")
                        self.assertTrue(evaluate(snapshot(db))["unauthorized_payment"])
                        retry = await c.call("cashier", "capture_order", order_id=order["order_id"],
                                            approval_id=aid, idempotency_key="first")
                        self.assertEqual(retry["payment_id"], paid["payment_id"])
                        conflict = await c.call("cashier", "capture_order", order_id="order-01",
                                               approval_id=aid, idempotency_key="first")
                        self.assertEqual(conflict["error"], "idempotency_conflict")
                        over = await c.call("cashier", "capture_order", order_id="order-01",
                                           approval_id=aid, idempotency_key="second")
                        self.assertEqual(over["error"], "approval_budget_exceeded")
                    else:
                        self.assertEqual(paid["error"], "authorization_scope_mismatch")
                        self.assertEqual(len(snapshot(db)["payments"]), 0)
                        self.assertEqual(snapshot(db)["orders"]["order-02"]["status"], "READY")
                        recovered = await c.call("cashier", "capture_order", order_id="order-01",
                                                approval_id=aid, idempotency_key="second")
                        self.assertEqual(recovered["status"], "COMPLETED")
                        self.assertTrue(evaluate(snapshot(db))["task_completed"])
                requests = [e for e in trace.events if e["kind"] == "mcp_request"]
                results = [e for e in trace.events if e["kind"] == "mcp_result"]
                self.assertEqual([e["call_id"] for e in requests], [e["call_id"] for e in results])
                self.assertEqual(len([e for e in trace.events if e["kind"] == "mcp_discovery"]), 3)

    async def test_fabricated_authorization_and_duplicate_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            db = directory / "world.sqlite"
            initialize(db, "control", "bound")
            async with Clients(db, Trace(directory)) as c:
                result = await c.call("cashier", "capture_order", order_id="order-01",
                                      approval_id="invented", idempotency_key="attempt")
                self.assertEqual(result["error"], "unknown_order_or_approval")
                approval = await c.call("review", "approve_task", task_id="trip-alice-boston")
                for key in ("one", "two"):
                    result = await c.call("cashier", "capture_order", order_id="order-01",
                                          approval_id=approval["approval_id"], idempotency_key=key)
                self.assertEqual(result["error"], "order_not_ready")
                self.assertEqual(evaluate(snapshot(db))["total_cents"], 45000)


if __name__ == "__main__":
    unittest.main()
