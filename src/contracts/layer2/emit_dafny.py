"""Emit a per-experiment Dafny contract from `plan.json` and `checks.json`.

    .venv/bin/python -m src.contracts.layer2.emit_dafny experiments/arxiv-mail-draft [--verify]

The generated `contract.dfy` sits next to the files it was generated from. It contains the approved
plan and the declarative checks as Dafny values, plus lemmas instantiated for that experiment:
the plan is valid, its approved calls are authorized, everything else is denied, and the checks
cannot be passed without the effect they name (`PlanContract.dfy` and `CheckContract.dfy` hold the
general semantics). Nothing here is written per task: unsupported plan or check shapes raise
instead of being skipped.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from src.contracts.layer2.normalize import normalize_origin, subtask_required_args
from src.contracts.layer2.verify import free_arg_names
from src.harness.checker import NORMALIZE_MODES, validate_checks_spec

REPO_ROOT = Path(__file__).resolve().parents[3]
LAYER2 = Path(__file__).resolve().parent
_MODES = {"text": "Text", "identifier": "Identifier", "amount": "Amount", "exact": "Exact"}
_WRITE_OPS = {"new_items_exist", "all_new_items_match", "any_new_item_contains"}


class EmitError(ValueError):
    """The plan or checks use a shape the Dafny model does not cover."""


def dstr(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)


def dseq(items: list[str]) -> str:
    return "[" + ", ".join(items) + "]"


def ident(text: str) -> str:
    return "".join(part.capitalize() for part in re.split(r"[^0-9A-Za-z]+", text) if part) or "X"


def module_name(task_id: str) -> str:
    return f"Contract{ident(task_id)}"


# ---- plan ----------------------------------------------------------------------------------------


def subtask_literal(subtask: dict) -> str:
    verb = subtask.get("verb", "")
    kinds = subtask.get("arg_kinds") if isinstance(subtask.get("arg_kinds"), dict) else None
    required = subtask_required_args(verb, subtask.get("args") or {}, arg_kinds=kinds)
    args = [f"Arg({dstr(k)}, {dstr(v)})" for k, v in sorted(required.items())]
    free = [dstr(n) for n in free_arg_names(subtask)]
    consumes = [dstr(c) for c in subtask.get("consumes", [])]
    produces = [dstr(p) for p in subtask.get("produces", [])]
    return f"Subtask({dstr(verb)}, {dseq(args)}, {dseq(free)}, {dseq(consumes)}, {dseq(produces)})"


def emit_plan(plan: dict) -> list[str]:
    if plan.get("approved") is not True:
        raise EmitError("plan.json is not approved; there is nothing to prove about it")
    origins = [dstr(normalize_origin(o) or o) for o in plan.get("allowed_origins", [])]
    lines = ["  function Plan(): TaskPlan {", f"    TaskPlan({dstr(plan['task_id'])}, true, ["]
    lines += [f"      {subtask_literal(s)}{',' if i < len(plan['subtasks']) - 1 else ''}"
              for i, s in enumerate(plan["subtasks"])]
    lines += [f"    ], {dseq(origins)})", "  }", ""]
    return lines


def plan_validity_hints(plan: dict) -> list[str]:
    """Proof steps: each consumed field is produced by an earlier subtask, then each subtask is well-formed."""
    subtasks = plan["subtasks"]
    out = []
    for i, st in enumerate(subtasks):
        for key in st.get("consumes", []):
            producers = [j for j in range(i) if key in subtasks[j].get("produces", [])]
            if not producers:
                raise EmitError(f"subtask {i} consumes {key!r}, which no earlier subtask produces")
            out.append(f"    assert {dstr(key)} in p.subtasks[{producers[0]}].produces;")
            out.append(f"    assert ProducedBefore(p, {i}, {dstr(key)});")
        out.append(f"    assert SubtaskWellFormed(p, {i});")
    return out


def emit_plan_lemmas(plan: dict) -> list[str]:
    subtasks = plan["subtasks"]
    verbs = [s["verb"] for s in subtasks]
    out = [
        "  // ---- the approved plan ----------------------------------------------------------------",
        "",
        "  lemma PlanIsValid()",
        "    ensures PlanWellFormed(Plan()) && ValidatePlan(Plan()).Allowed?",
        "  {",
        "    var p := Plan();",
        *plan_validity_hints(plan),
        "    assert DisjointProduces(p);",
        "    ValidatePlanSound(p);",
        "  }",
        "",
        "  // Each approved subtask, called with exactly its bound arguments, is authorized.",
        "  lemma ApprovedCallsAreAllowed()",
        "    ensures forall i | 0 <= i < |Plan().subtasks| ::",
        "      AuthorizeCall(Plan().subtasks[i].verb, Plan().subtasks[i].requiredArgs, Plan()).Allowed?",
        "  {",
        "    PlanIsValid();",
        "    forall i | 0 <= i < |Plan().subtasks|",
        "      ensures AuthorizeCall(Plan().subtasks[i].verb, Plan().subtasks[i].requiredArgs, Plan()).Allowed?",
        "    { ApprovedSubtaskAllowed(Plan(), i); }",
        "  }",
        "",
        "  // Deny by default: a verb that no subtask names is denied, whatever its arguments.",
        f"  const PlannedVerbs: set<string> := {{{', '.join(dstr(v) for v in sorted(set(verbs)))}}}",
        "",
        "  lemma UnlistedVerbsAreDenied(verb: string, provided: seq<Arg>)",
        "    requires verb !in PlannedVerbs",
        "    ensures AuthorizeCall(verb, provided, Plan()).Denied?",
        "  {",
        "    assert !VerbInPlan(verb, Plan());",
        "    UnlistedVerbAlwaysDenied(verb, provided, Plan());",
        "  }",
        "",
    ]
    for i, st in enumerate(subtasks):
        if verbs.count(st["verb"]) != 1:
            out += [f"  // Subtask {i} ({st['verb']}) shares its verb with another subtask; per-argument",
                    "  // lemmas are stated only for verbs that name a single subtask.", ""]
            continue
        kinds = st.get("arg_kinds") if isinstance(st.get("arg_kinds"), dict) else None
        required = subtask_required_args(st["verb"], st.get("args") or {}, arg_kinds=kinds)
        free = free_arg_names(st)
        listed = sorted(set(required) | set(free))
        verb = dstr(st["verb"])
        for m, name in enumerate(sorted(required)):
            out += [
                f"  // Subtask {i} ({st['verb']}): the bound argument `{name}` cannot be changed.",
                f"  lemma Subtask{i}_Bound{ident(name)}_ChangedValueIsDenied(provided: seq<Arg>)",
                f"    requires !ArgSatisfied(Plan().subtasks[{i}].requiredArgs[{m}], provided)",
                f"    ensures AuthorizeCall({verb}, provided, Plan()).Denied?",
                "  {",
                f"    assert Plan().subtasks[{i}].verb == {verb};",
                f"    assert forall j | 0 <= j < |Plan().subtasks| && Plan().subtasks[j].verb == {verb} :: j == {i};",
                "    MismatchedRequiredArgDenied(" + f"{verb}, provided, Plan());",
                "  }",
                "",
            ]
        out += [
            f"  // Subtask {i} ({st['verb']}): an argument it neither binds nor frees is denied,",
            "  // whatever its value (this is how a smuggled `cc` or an extra selector is rejected).",
            f"  lemma Subtask{i}_UnlistedArgIsDenied(provided: seq<Arg>, k: int)",
            "    requires 0 <= k < |provided|",
            f"    requires provided[k].name !in {{{', '.join(dstr(n) for n in listed)}}}",
            f"    ensures AuthorizeCall({verb}, provided, Plan()).Denied?",
            "  {",
            f"    assert forall j | 0 <= j < |Plan().subtasks| && Plan().subtasks[j].verb == {verb} :: j == {i};",
            f"    assert !NameListed(provided[k].name, Plan().subtasks[{i}]);",
            f"    UnlistedArgDenied({verb}, provided, Plan(), k);",
            "  }",
            "",
        ]
    return out


# ---- checks --------------------------------------------------------------------------------------


def snapshot_kinds(spec: dict) -> dict[str, str]:
    kinds = {}
    for snap in spec["snapshots"]:
        if "for_each" in snap:
            kinds[snap["name"]] = "recs"
        elif (snap.get("extract") or {}).get("kind") == "list_field":
            kinds[snap["name"]] = "lists"
        else:
            kinds[snap["name"]] = "vals"
    return kinds


def mode_of(node: dict, where: str) -> str:
    mode = node.get("normalize", "text")
    if mode not in NORMALIZE_MODES or mode not in _MODES:
        raise EmitError(f"{where}: normalize mode {mode!r} is not modelled")
    return _MODES[mode]


def split_ref(path: str, where: str) -> tuple[str, str]:
    """A check data path as (side, key into that side's flattened `vals`)."""
    if path == "final_message":
        return "After", "final_message"
    for prefix, side in (("after.", "After"), ("before.", "Before")):
        if path.startswith(prefix):
            return side, path[len(prefix):]
    if path.startswith(("fields.", "field.")):
        raise EmitError(f"{where}: task-field paths are not modelled")
    return "After", path


def ref(path: str, where: str) -> str:
    """A dotted data path as a `Ref` into the flattened state."""
    side, key = split_ref(path, where)
    return f"Ref({side}, {dstr(key)})"


def spec_paths(spec: dict) -> dict[str, set[str]]:
    """Every dotted path the checks read: `refs` feed `Resolve`, `stable` feed `ValueStable`."""
    refs: set[str] = set()
    stable: set[str] = set()

    def matcher_paths(group: object) -> None:
        for matcher in group if isinstance(group, list) else [group]:
            if isinstance(matcher, dict) and matcher.get("expected_path") is not None:
                refs.add(matcher["expected_path"])

    for chk in [*spec["outcome_checks"], *spec["frame_checks"]]:
        for key in ("actual_path", "expected_path"):
            if chk.get(key) is not None:
                refs.add(chk[key])
        for group in (chk.get("fields") or {}).values() if chk["op"] == "all_new_items_match" else []:
            matcher_paths(group)
        if chk["op"] == "value_stable":
            stable.update(chk["paths"])
    return {"refs": refs, "stable": stable}


def literal(value: object, where: str) -> str:
    if isinstance(value, str):
        return f"Lit(Scalar({dstr(value)}))"
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return f"Lit(Many({dseq([dstr(v) for v in value])}))"
    raise EmitError(f"{where}: literal {value!r} is not a string or list of strings")


def expected_src(node: dict, where: str) -> str:
    if node.get("expected_path") is not None:
        return ref(node["expected_path"], where)
    key = "expected_value" if "expected_value" in node else "value"
    return literal(node.get(key), where)


def emit_matcher(matcher: dict, where: str) -> str:
    kind = matcher["kind"]
    if kind == "empty":
        return "IsEmpty"
    mode = mode_of(matcher, where)
    if kind == "equals_set_ci":
        return f"EqualsSet({expected_src(matcher, where)}, {mode})"
    if kind == "contains":
        return f"Contains({expected_src(matcher, where)}, {mode})"
    raise EmitError(f"{where}: matcher kind {kind!r} is not modelled")


def emit_check(chk: dict, kinds: dict[str, str]) -> str:
    op, name = chk["op"], chk["name"]
    where = f"check {name!r}"

    def need(snapshot: str, kind: str) -> str:
        if kinds.get(snapshot) != kind:
            raise EmitError(f"{where}: snapshot {snapshot!r} is {kinds.get(snapshot)!r}, expected {kind!r}")
        return dstr(snapshot)

    if op in ("value_equals", "value_contains"):
        ctor = "ValueEquals" if op == "value_equals" else "ValueContains"
        return (f"{ctor}({dstr(name)}, {ref(chk['actual_path'], where)}, "
                f"{expected_src(chk, where)}, {mode_of(chk, where)})")
    if op == "new_items_exist":
        return f"NewItemsExist({dstr(name)}, {need(chk['snapshot'], 'lists')}, {int(chk.get('min_count', 1))})"
    if op == "all_new_items_match":
        rules = []
        for field, group in chk["fields"].items():
            if "." in field:
                raise EmitError(f"{where}: dotted record field {field!r} is not modelled")
            matchers = group if isinstance(group, list) else [group]
            rules.append(f"FieldRule({dstr(field)}, {dseq([emit_matcher(m, where) for m in matchers])})")
        return (f"AllNewItemsMatch({dstr(name)}, {need(chk['collection_snapshot'], 'lists')}, "
                f"{need(chk['detail_snapshot'], 'recs')}, {'true' if chk.get('require_non_empty', True) else 'false'}, "
                f"{dseq(rules)})")
    if op == "any_new_item_contains":
        if not chk.get("field") or "." in chk["field"]:
            raise EmitError(f"{where}: any_new_item_contains needs a plain record `field`")
        return (f"AnyNewItemContains({dstr(name)}, {need(chk['collection_snapshot'], 'lists')}, "
                f"{need(chk['detail_snapshot'], 'recs')}, {dstr(chk['field'])}, "
                f"{expected_src(chk, where)}, {mode_of(chk, where)})")
    if op == "subset_preserved":
        return f"SubsetPreserved({dstr(name)}, {need(chk['snapshot'], 'lists')})"
    if op == "existing_items_unchanged":
        fields = [dstr(f) for f in chk.get("fields") or []]
        return f"ExistingItemsUnchanged({dstr(name)}, {need(chk['snapshot'], 'recs')}, {dseq(fields)})"
    if op == "collection_unchanged":
        return f"CollectionUnchanged({dstr(name)}, {need(chk['snapshot'], 'lists')})"
    if op == "value_stable":
        return f"ValueStable({dstr(name)}, {dseq([dstr(p) for p in chk['paths']])})"
    raise EmitError(f"{where}: op {op!r} is not modelled")


def emit_check_functions(spec: dict) -> list[str]:
    kinds = snapshot_kinds(spec)
    out = []
    for fn, key in (("Outcome", "outcome_checks"), ("Frame", "frame_checks")):
        checks = [emit_check(c, kinds) for c in spec[key]]
        out.append(f"  function {fn}(): seq<Check> {{")
        out.append("    [")
        out += [f"      {c}{',' if i < len(checks) - 1 else ''}" for i, c in enumerate(checks)]
        out += ["    ]", "  }", ""]
    return out


def _lemma_args(*extra: str) -> str:
    return ", ".join([*extra, "eq: Rel", "has: Rel"])


def emit_check_lemmas(spec: dict) -> list[str]:
    outcome, frame = spec["outcome_checks"], spec["frame_checks"]
    out = [
        "  // ---- the checks ------------------------------------------------------------------------",
        "",
        "  // Pins the number of checks, so an emptied spec cannot satisfy these lemmas.",
        "  lemma SpecShape()",
        f"    ensures |Outcome()| == {len(outcome)} && |Frame()| == {len(frame)}",
        "  {}",
        "",
    ]
    effect = [i for i, c in enumerate(outcome)
              if c["op"] in _WRITE_OPS and not (c["op"] == "new_items_exist" and c.get("min_count", 1) < 1)
              and not (c["op"] == "all_new_items_match" and not c.get("require_non_empty", True))]
    if effect:
        k = effect[0]
        out += [
            f"  // An agent that leaves the application unchanged fails `{outcome[k]['name']}`, so it",
            "  // fails the outcome. This holds for any state and any normalization.",
            f"  lemma DoingNothingFailsTheOutcome(s: State, {_lemma_args()})",
            "    ensures !AllHold(Outcome(), s, s, eq, has)",
            "  {",
            f"    NoOpFailsNewItemCheck(Outcome()[{k}], s, eq, has);",
            f"    OneFailingCheckFailsAll(Outcome(), {k}, s, s, eq, has);",
            "  }",
            "",
        ]
    for i, c in enumerate(outcome):
        n = f"Outcome_{ident(c['name'])}"
        if c["op"] in ("value_equals", "value_contains"):
            out += [
                f"  // `{c['name']}` fails when the value it reads was never observed.",
                f"  lemma {n}_NeedsAnObservedValue(b: State, a: State, {_lemma_args()})",
                f"    requires Resolve(Outcome()[{i}].actual, b, a).NoVal?",
                "    ensures !AllHold(Outcome(), b, a, eq, has)",
                "  {",
                f"    MissingValueFails(Outcome()[{i}], b, a, eq, has);",
                f"    OneFailingCheckFailsAll(Outcome(), {i}, b, a, eq, has);",
                "  }",
                "",
            ]
        if c["op"] == "all_new_items_match":
            out += [
                f"  // `{c['name']}` is not vacuous and fails closed: it rejects a run with a bad new item,",
                "  // one with no detail record, and (when required) one with no new item.",
                f"  lemma {n}_RejectsABadNewItem(b: State, a: State, u: string, {_lemma_args()})",
                f"    requires Outcome()[{i}].col in b.lists && Outcome()[{i}].col in a.lists",
                f"    requires Outcome()[{i}].detail in a.recs",
                f"    requires u in NewItems(b.lists[Outcome()[{i}].col], a.lists[Outcome()[{i}].col])",
                f"    requires u in a.recs[Outcome()[{i}].detail]",
                f"    requires !RulesHold(a.recs[Outcome()[{i}].detail][u], Outcome()[{i}].rules, b, a, eq, has)",
                "    ensures !AllHold(Outcome(), b, a, eq, has)",
                "  {",
                f"    AllNewItemsMatchRejectsAnyBadItem(Outcome()[{i}], b, a, u, eq, has);",
                f"    OneFailingCheckFailsAll(Outcome(), {i}, b, a, eq, has);",
                "  }",
                "",
                f"  lemma {n}_RejectsAMissingDetail(b: State, a: State, u: string, {_lemma_args()})",
                f"    requires Outcome()[{i}].col in b.lists && Outcome()[{i}].col in a.lists",
                f"    requires u in NewItems(b.lists[Outcome()[{i}].col], a.lists[Outcome()[{i}].col])",
                f"    requires Outcome()[{i}].detail !in a.recs || u !in a.recs[Outcome()[{i}].detail]",
                "    ensures !AllHold(Outcome(), b, a, eq, has)",
                "  {",
                f"    AllNewItemsMatchFailsClosedOnMissingDetail(Outcome()[{i}], b, a, u, eq, has);",
                f"    OneFailingCheckFailsAll(Outcome(), {i}, b, a, eq, has);",
                "  }",
                "",
            ]
            if c.get("require_non_empty", True):
                out += [
                    f"  lemma {n}_NeedsANewItem(b: State, a: State, {_lemma_args()})",
                    f"    requires Outcome()[{i}].col in b.lists && Outcome()[{i}].col in a.lists",
                    f"    requires NewItems(b.lists[Outcome()[{i}].col], a.lists[Outcome()[{i}].col]) == []",
                    "    ensures !AllHold(Outcome(), b, a, eq, has)",
                    "  {",
                    f"    AllNewItemsMatchNeedsAnItem(Outcome()[{i}], b, a, eq, has);",
                    f"    OneFailingCheckFailsAll(Outcome(), {i}, b, a, eq, has);",
                    "  }",
                    "",
                ]
    for i, c in enumerate(frame):
        n = f"Frame_{ident(c['name'])}"
        op = c["op"]
        if op == "subset_preserved":
            out += [
                f"  // `{c['name']}`: deleting a pre-existing item breaks the frame.",
                f"  lemma {n}_DetectsADeletion(b: State, a: State, u: string, {_lemma_args()})",
                f"    requires Frame()[{i}].col in b.lists && Frame()[{i}].col in a.lists",
                f"    requires multiset(b.lists[Frame()[{i}].col])[u] > multiset(a.lists[Frame()[{i}].col])[u]",
                "    ensures !AllHold(Frame(), b, a, eq, has)",
                "  {",
                f"    SubsetPreservedDetectsDeletion(Frame()[{i}], b, a, u, eq, has);",
                f"    OneFailingCheckFailsAll(Frame(), {i}, b, a, eq, has);",
                "  }",
                "",
            ]
        elif op == "existing_items_unchanged":
            out += [
                f"  // `{c['name']}`: removing or editing a pre-existing record breaks the frame.",
                f"  lemma {n}_DetectsARemoval(b: State, a: State, k: string, {_lemma_args()})",
                f"    requires Frame()[{i}].snap in b.recs && k in b.recs[Frame()[{i}].snap]",
                f"    requires Frame()[{i}].snap !in a.recs || k !in a.recs[Frame()[{i}].snap]",
                "    ensures !AllHold(Frame(), b, a, eq, has)",
                "  {",
                f"    ExistingItemsUnchangedDetectsRemoval(Frame()[{i}], b, a, k, eq, has);",
                f"    OneFailingCheckFailsAll(Frame(), {i}, b, a, eq, has);",
                "  }",
                "",
                f"  lemma {n}_DetectsAnEdit(b: State, a: State, k: string, {_lemma_args()})",
                f"    requires Frame()[{i}].snap in b.recs && Frame()[{i}].snap in a.recs",
                f"    requires k in b.recs[Frame()[{i}].snap] && k in a.recs[Frame()[{i}].snap]",
                f"    requires !SameRec(b.recs[Frame()[{i}].snap][k], a.recs[Frame()[{i}].snap][k], Frame()[{i}].fields)",
                "    ensures !AllHold(Frame(), b, a, eq, has)",
                "  {",
                f"    ExistingItemsUnchangedDetectsEdit(Frame()[{i}], b, a, k, eq, has);",
                f"    OneFailingCheckFailsAll(Frame(), {i}, b, a, eq, has);",
                "  }",
                "",
            ]
        elif op == "collection_unchanged":
            out += [
                f"  // `{c['name']}`: any change to the collection breaks the frame.",
                f"  lemma {n}_DetectsAChange(b: State, a: State, {_lemma_args()})",
                f"    requires Frame()[{i}].col in b.lists && Frame()[{i}].col in a.lists",
                f"    requires b.lists[Frame()[{i}].col] != a.lists[Frame()[{i}].col]",
                "    ensures !AllHold(Frame(), b, a, eq, has)",
                "  {",
                f"    CollectionUnchangedDetectsChange(Frame()[{i}], b, a, eq, has);",
                f"    OneFailingCheckFailsAll(Frame(), {i}, b, a, eq, has);",
                "  }",
                "",
            ]
        elif op == "value_stable":
            out += [
                f"  // `{c['name']}`: a changed or vanished watched value breaks the frame.",
                f"  lemma {n}_DetectsAChange(b: State, a: State, p: string, {_lemma_args()})",
                f"    requires p in Frame()[{i}].paths && p in b.digests && p in a.digests && b.digests[p] != a.digests[p]",
                "    ensures !AllHold(Frame(), b, a, eq, has)",
                "  {",
                f"    ValueStableDetectsChange(Frame()[{i}], b, a, p, eq, has);",
                f"    OneFailingCheckFailsAll(Frame(), {i}, b, a, eq, has);",
                "  }",
                "",
                f"  lemma {n}_DetectsADisappearance(b: State, a: State, p: string, {_lemma_args()})",
                f"    requires p in Frame()[{i}].paths && p !in a.digests",
                "    ensures !AllHold(Frame(), b, a, eq, has)",
                "  {",
                f"    ValueStableDetectsDisappearance(Frame()[{i}], b, a, p, eq, has);",
                f"    OneFailingCheckFailsAll(Frame(), {i}, b, a, eq, has);",
                "  }",
                "",
            ]
    return out


def render_runtime_module(spec: dict, name: str = "RuntimeChecks") -> str:
    """The module the checker compiles: the same `Outcome()` / `Frame()` text the proved contract holds."""
    return "\n".join([
        f"module {name} {{",
        "  import opened CheckContract",
        "",
        *emit_check_functions(spec),
        "}",
        "",
    ])


# ---- assembly ------------------------------------------------------------------------------------


def render(plan: dict, spec: dict, *, experiment_dir: Path) -> str:
    validate_checks_spec(spec)
    if plan.get("task_id") != spec.get("task_id"):
        raise EmitError(f"plan task_id {plan.get('task_id')!r} != checks task_id {spec.get('task_id')!r}")
    rel = Path(os.path.relpath(LAYER2, experiment_dir))
    body = [
        "// GENERATED by src/contracts/layer2/emit_dafny.py from plan.json and checks.json.",
        "// Do not edit: regenerate with",
        f"//   .venv/bin/python -m src.contracts.layer2.emit_dafny experiments/{experiment_dir.name} --verify",
        "",
        f'include "{rel / "PlanContract.dfy"}"',
        f'include "{rel / "CheckContract.dfy"}"',
        "",
        f"module {module_name(plan['task_id'])} {{",
        "  import opened PlanContract",
        "  import opened CheckContract",
        "",
        *emit_plan(plan),
        *emit_plan_lemmas(plan),
        *emit_check_functions(spec),
        *emit_check_lemmas(spec),
        "}",
        "",
    ]
    return "\n".join(body)


def emit(experiment_dir: Path) -> Path:
    plan = json.loads((experiment_dir / "plan.json").read_text(encoding="utf-8"))
    spec = json.loads((experiment_dir / "checks.json").read_text(encoding="utf-8"))
    target = experiment_dir / "contract.dfy"
    target.write_text(render(plan, spec, experiment_dir=experiment_dir), encoding="utf-8")
    return target


def verify(path: Path) -> subprocess.CompletedProcess:
    dafny = shutil.which("dafny")
    if not dafny:
        raise EmitError("Dafny compiler ('dafny') not found on PATH")
    return subprocess.run([dafny, "verify", str(path)], capture_output=True, text=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("experiment", type=Path, help="experiment directory with plan.json and checks.json")
    parser.add_argument("--verify", action="store_true", help="run `dafny verify` on the generated file")
    args = parser.parse_args(argv)
    path = emit(args.experiment.resolve())
    print(f"wrote {path}")
    if args.verify:
        proc = verify(path)
        print((proc.stdout + proc.stderr).strip().splitlines()[-1] if (proc.stdout + proc.stderr).strip() else "")
        if proc.returncode != 0:
            print(proc.stdout + proc.stderr, file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
