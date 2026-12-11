"""Evaluate `checks.json` with the compiled Dafny `CheckContract`.

`evaluate_checks_dafny` flattens the host's before/after snapshots into the `CheckContract.State`
datatype and asks the compiled `EvalCheck` for each check. The checks themselves are the `Outcome()`
and `Frame()` values generated from `checks.json` by `emit_dafny.py`: the same text that
`experiments/<name>/contract.dfy` proves lemmas about. Python's own text normalizers are passed in as
the `eq` and `has` relations, so they stay the trusted piece they were before; everything else the
checks decide (new items, frame, set matching, conjunction) is the verified Dafny semantics.

`shadow_mismatches` compares those results with the original Python evaluator in `checker.py`.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
from pathlib import Path
from typing import Any

from src.contracts.dafny import compile_dafny_source, from_dafny_str, to_dafny_str
from src.contracts.layer2 import emit_dafny
from src.harness import checker

CHECK_CONTRACT = Path(emit_dafny.LAYER2) / "CheckContract.dfy"
_MODES = {"Text": "text", "Identifier": "identifier", "Amount": "amount", "Exact": "exact"}


class CheckEngineMismatch(RuntimeError):
    """The Dafny and Python evaluators disagree about a check."""


@lru_cache(maxsize=32)
def _compiled(spec_key: str) -> tuple[Any, Any]:
    spec = json.loads(spec_key)
    source = CHECK_CONTRACT.read_text(encoding="utf-8") + "\n" + emit_dafny.render_runtime_module(spec)
    digest = hashlib.sha256(source.encode("utf-8")).hexdigest()[:12]
    mod, rt, *_ = compile_dafny_source(source, "RuntimeChecks", f"runtime_checks_{digest}")
    return mod, rt


def compiled_checks(spec: dict) -> tuple[Any, Any]:
    """(module, dafny runtime) with `Outcome()` / `Frame()` generated from `spec`."""
    emit_dafny.snapshot_kinds(spec)  # raises early for malformed snapshot lists
    return _compiled(json.dumps(spec, sort_keys=True))


# ---- flattening ----------------------------------------------------------------------------------


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _item_string(item: Any) -> str:
    return item if isinstance(item, str) else json.dumps(item, sort_keys=True, default=str)


class _Builder:
    def __init__(self, mod: Any, rt: Any) -> None:
        self.cc = mod.CheckContract
        self.rt = rt

    def s(self, text: str):
        return to_dafny_str(self.rt, text)

    def seq(self, items):
        return self.rt.SeqWithoutIsStrInference(list(items))

    def map(self, pairs: dict):
        return self.rt.Map(pairs)

    def val(self, value: Any):
        """Textual view of a JSON value; anything else is an opaque digest."""
        if value is None:
            return self.cc.Val_Null()
        text = checker._scalar_text(value)
        if text is not None:
            return self.cc.Val_Scalar(self.s(text))
        if isinstance(value, list) and all(checker._scalar_text(v) is not None for v in value):
            return self.cc.Val_Many(self.seq(self.s(checker._scalar_text(v)) for v in value))
        return self.cc.Val_Blob(self.s(_digest(value)))

    def rec(self, item: dict):
        return self.map({self.s(str(k)): self.val(v) for k, v in item.items()})

    def state(self, spec: dict, snaps: dict, final_message: str, paths: dict[str, set[str]], side: str):
        kinds = emit_dafny.snapshot_kinds(spec)
        lists, recs, vals, digests = {}, {}, {}, {}
        for name, kind in kinds.items():
            value = snaps.get(name)
            if kind == "lists" and isinstance(value, list):
                lists[self.s(name)] = self.seq(self.s(_item_string(i)) for i in value)
            elif kind == "recs" and isinstance(value, dict):
                recs[self.s(name)] = self.map(
                    {self.s(str(k)): self.rec(v) for k, v in value.items() if isinstance(v, dict)}
                )
        for path in paths["refs"]:
            ref_side, key = emit_dafny.split_ref(path, "check path")
            if ref_side != side:
                continue
            if key == "final_message" and path == "final_message":
                vals[self.s(key)] = self.val(final_message)
                continue
            found = checker._get_path(snaps, key)
            if found is not checker._MISSING:
                vals[self.s(key)] = self.val(found)
        for path in paths["stable"]:
            found = checker._get_path(snaps, path)
            if found is not checker._MISSING:
                digests[self.s(path)] = self.s(_digest(found))
        return self.cc.State_State(self.map(lists), self.map(recs), self.map(vals), self.map(digests))


def _relations(mod: Any):
    cc = mod.CheckContract

    def mode_of(m: Any) -> str:
        return _MODES[type(m).__name__.split("_")[-1]]

    def eq(m: Any, left, right) -> bool:
        mode = mode_of(m)
        return checker._equals_normalized(
            checker._match_text(from_dafny_str(left), mode), checker._match_text(from_dafny_str(right), mode), mode
        )

    def has(m: Any, hay, needle) -> bool:
        mode = mode_of(m)
        return checker._contains_normalized(
            checker._match_text(from_dafny_str(needle), mode), checker._match_text(from_dafny_str(hay), mode), mode
        )

    del cc
    return eq, has


# ---- evaluation ----------------------------------------------------------------------------------


def evaluate_checks_dafny(
    spec: dict[str, Any], before: dict[str, Any], after: dict[str, Any], *, final_message: str = ""
) -> dict[str, dict[str, bool]]:
    """Per-check verdicts from the compiled `EvalCheck`, as {"outcome": {...}, "frame": {...}}."""
    checker.validate_checks_spec(spec)
    mod, rt = compiled_checks(spec)
    builder = _Builder(mod, rt)
    paths = emit_dafny.spec_paths(spec)
    b = builder.state(spec, before, final_message, paths, "Before")
    a = builder.state(spec, after, final_message, paths, "After")
    eq, has = _relations(mod)
    cc = mod.CheckContract
    out: dict[str, dict[str, bool]] = {}
    for group, fn, key in (("outcome", mod.default__.Outcome, "outcome_checks"),
                           ("frame", mod.default__.Frame, "frame_checks")):
        checks = fn()
        results = {
            chk["name"]: bool(cc.default__.EvalCheck(checks[i], b, a, eq, has))
            for i, chk in enumerate(spec[key])
        }
        conj = bool(cc.default__.AllHold(checks, b, a, eq, has))
        if conj != all(results.values()):  # AllHold is the proved conjunction; keep the two in step
            raise CheckEngineMismatch(f"{group}: AllHold disagrees with the per-check results")
        out[group] = results
    return out


def shadow_mismatches(
    spec: dict[str, Any],
    fields: dict[str, Any],
    before: dict[str, Any],
    after: dict[str, Any],
    *,
    final_message: str = "",
) -> list[str]:
    """Names of checks on which the Python evaluator and the Dafny evaluator disagree."""
    dafny = evaluate_checks_dafny(spec, before, after, final_message=final_message)
    bad = []
    for group, key in (("outcome", "outcome_checks"), ("frame", "frame_checks")):
        for chk in spec[key]:
            py = checker._eval_one_check(chk, fields, before, after, final_message=final_message)
            if py != dafny[group][chk["name"]]:
                bad.append(f"{group}:{chk['name']} (python={py}, dafny={dafny[group][chk['name']]})")
    return bad
