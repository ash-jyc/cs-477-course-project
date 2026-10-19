"""Small JSON bridge to freshly verified, compiled Dafny code.

This Python boundary is tested, not formally verified. No policy logic is
reimplemented here: Allowed, Step, and Valid execute the Dafny-generated code.
"""
from __future__ import annotations

import copy
import hashlib
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parent
POLICY = dict(task="task-1", buyer="alice", merchant="mug-store", sku="blue-mug",
              quantity=1, maxTotal=3000, currency="USD", expires=10)
QUOTE = dict(order="order-1", task="task-1", buyer="alice", merchant="mug-store",
             sku="blue-mug", quantity=1, total=2500, currency="USD", expires=3)
_BUILD = None
_MODULE = None
_PROOF = None


def build_kernel():
    """Once per process: verify a source snapshot and import that exact build."""
    global _BUILD, _MODULE, _PROOF
    if _MODULE is not None:
        return _MODULE, _PROOF
    _BUILD = tempfile.TemporaryDirectory(prefix="purchase-dafny-")
    directory = Path(_BUILD.name)
    source = (ROOT / "Protocol.dfy").read_bytes()
    (directory / "Protocol.dfy").write_bytes(source)
    command = ["dafny", "build", str(directory / "Protocol.dfy"), "--target", "py",
               "--output", str(directory / "Kernel"), "--allow-warnings=false",
               "--verification-time-limit", "20"]
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    transcript = result.stdout + result.stderr
    if result.returncode or "verified, 0 errors" not in transcript:
        raise RuntimeError("Kernel verification/build failed:\n" + transcript)
    # Fail rather than silently importing a previously loaded different build.
    if "Purchase" in sys.modules:
        raise RuntimeError("A different Purchase module was already imported")
    sys.path.insert(0, str(directory / "Kernel-py"))
    _MODULE = importlib.import_module("Purchase")
    _PROOF = {"source_sha256": hashlib.sha256(source).hexdigest(),
              "verified": True, "transcript": transcript.strip()}
    return _MODULE, _PROOF


def _typed_record(record, fields, natural_fields, constructor):
    import _dafny
    if type(record) is not dict or set(record) != set(fields):
        raise ValueError("Expected exactly these fields: " + ", ".join(fields))
    values = []
    for name in fields:
        value = record[name]
        if name in natural_fields:
            if type(value) is not int or value < 0:
                raise ValueError(name + " must be a nonnegative integer (not bool/float/string)")
        else:
            if type(value) is not str or len(value) > 200:
                raise ValueError(name + " must be a string of at most 200 characters")
            value = _dafny.SeqWithoutIsStrInference(map(_dafny.CodePoint, value))
        values.append(value)
    return constructor(*values)


class Ledger:
    def __init__(self):
        self.module, self.proof = build_kernel()
        m = self.module
        self._policy = _typed_record(POLICY, tuple(POLICY), {"quantity", "maxTotal", "expires"}, m.Policy_Policy)
        self._quote = self.parse_quote(QUOTE)
        self._state = m.default__.Initial(10000, 2)
        self._lock = threading.RLock()
        self.events = []

    def parse_quote(self, value):
        return _typed_record(value, tuple(QUOTE), {"quantity", "total", "expires"}, self.module.Quote_Quote)

    def snapshot(self):
        import _dafny
        with self._lock:
            result = self._state._asdict()
            result["phase"] = _dafny.string_of(result["phase"]).split(".")[-1]
            result["paidTo"] = "".join(result["paidTo"])
            return result

    def valid(self):
        with self._lock:
            return self.module.default__.Valid(self._policy, self._quote, 10000, 2, self._state)

    def propose(self, actor: str, operation: str, **arguments):
        m = self.module
        with self._lock:
            before = self.snapshot()
            try:
                constructors = {"reserve": m.Action_Reserve, "hold": m.Action_Hold,
                                "report": m.Action_Report}
                if operation in constructors and set(arguments) == {"terms"}:
                    action = constructors[operation](self.parse_quote(arguments["terms"]))
                elif operation == "settle" and set(arguments) == {"stock_terms", "payment_terms"}:
                    action = m.Action_Settle(m.Evidence_Evidence(
                        self.parse_quote(arguments["stock_terms"]),
                        self.parse_quote(arguments["payment_terms"])))
                elif operation == "cancel" and not arguments:
                    action = m.Action_Cancel()
                else:
                    raise ValueError("Unknown operation or unexpected arguments")
                accepted = m.default__.Allowed(self._policy, self._quote, self._state, action)
                self._state = m.default__.Step(self._policy, self._quote, self._state, action)
                reason = "accepted" if accepted else "phase, authorization, quote binding, funds, stock, or expiry check failed"
            except ValueError as exc:
                accepted, reason = False, str(exc)
            after = self.snapshot()
            invariant = self.valid()
            event = {"actor": actor, "operation": operation, "arguments": copy.deepcopy(arguments),
                     "accepted": accepted, "reason": reason, "before": before, "after": after,
                     "invariant": invariant}
            self.events.append(event)
            if not invariant or (not accepted and before != after):
                raise RuntimeError("Runtime invariant violation")
            # This is authoritative service evidence, not a proof or signature.
            result = {"accepted": accepted, "reason": reason, "state": after}
            if accepted:
                result["terms"] = copy.deepcopy(QUOTE)
            return result

    def save(self, path):
        Path(path).write_text(json.dumps(self.events, indent=2) + "\n")
