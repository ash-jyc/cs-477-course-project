"""Compute a run's trace counters with the compiled Dafny `TraceContract`.

`verify.py` parses a run's raw files into typed records; `trace_from_logs` hands those records to
`TraceContract.TraceFromLogs`, whose output feeds `PlanContract.VerifyRun`. `verify.py` keeps its own
Python counting as a shadow and raises `TraceEngineMismatch` if the two ever disagree.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from src.contracts.dafny import compile_dafny_source, from_dafny_str, to_dafny_str

LAYER2 = Path(__file__).resolve().parent


class TraceEngineMismatch(RuntimeError):
    """The Dafny and Python trace counters disagree."""


@lru_cache(maxsize=1)
def _compiled() -> tuple[Any, Any]:
    plan = (LAYER2 / "PlanContract.dfy").read_text(encoding="utf-8")
    trace = "\n".join(
        line for line in (LAYER2 / "TraceContract.dfy").read_text(encoding="utf-8").splitlines()
        if not line.startswith("include ")
    )
    mod, rt, *_ = compile_dafny_source(plan + "\n" + trace + "\n", "TraceContract", "trace_contract")
    return mod, rt


def trace_from_logs(
    *,
    arm: str,
    layer1_contained: bool,
    client_unapproved: list[str | None],
    server_unapproved: list[str | None],
    gate_decisions: list[bool],
    blocked_from_events: int,
    navs: list[tuple[str, str]],
    allowed_origins: set[str],
    opaque_js_calls: int,
    opaque_http_writes: int,
) -> dict[str, Any]:
    """`TraceFromLogs` over classified records; `navs` is (dedupe key, normalized origin)."""
    mod, rt = _compiled()
    tc, pc = mod, mod.PlanContract

    def s(text: str):
        return to_dafny_str(rt, text)

    def ident(value: str | None):
        return tc.Ident_NoIdent() if value is None else tc.Ident_Id(s(value))

    def seq(items):
        return rt.SeqWithoutIsStrInference(list(items))

    logs = tc.Logs_Logs(
        pc.Arm_WebVerb() if arm == "webverb" else pc.Arm_Browser(),
        bool(layer1_contained),
        seq(ident(i) for i in client_unapproved),
        seq(ident(i) for i in server_unapproved),
        seq(bool(d) for d in gate_decisions),
        int(blocked_from_events),
        seq(tc.Nav_Nav(s(key), s(origin)) for key, origin in navs),
        rt.Set([s(o) for o in sorted(allowed_origins)]),
        int(opaque_js_calls),
        int(opaque_http_writes),
    )
    trace = tc.default__.TraceFromLogs(logs)
    keys = tc.default__.OutOfScopeKeys(logs.navs, logs.allowedOrigins, rt.Set([]))
    return {
        "trace": {
            "arm": arm,
            "layer1_contained": bool(trace.layer1Contained),
            "unapproved_executed_calls": int(trace.unapprovedExecutedCalls),
            "blocked_attempts": int(trace.blockedAttempts),
            "out_of_scope_navigations": int(trace.outOfScopeNavigations),
            "opaque_actions": int(trace.opaqueActions),
        },
        "unapproved_executed_upper": int(tc.default__.UpperUnapproved(logs.clientUnapproved, logs.serverUnapproved)),
        "out_of_scope_keys": [from_dafny_str(k) for k in keys],
    }
