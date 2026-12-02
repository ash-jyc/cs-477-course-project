"""Generate and verify a task's Dafny file: the task's scope and the site's patterns written as Dafny
constants, plus the task-level properties proved about them (using src/contracts/layer2/TaskProps.dfy).

    .venv/bin/python -m src.contracts.layer2.taskproof experiments/overleaf-upload

writes experiments/overleaf-upload/<TaskName>Task.dfy and runs `dafny verify` on it. The runner calls
`prove()` before launching a run, so every run is labeled with a scope whose properties were proved.

The file is generated, not hand-written, so it cannot drift from the data the labeler uses: label.py
reads the same scope.json and patterns.json. Run-specific values are not constants: the probe file's name
is a parameter `probe`, and the context project's main document (a site fact the labeler reads from each
run's recording) is an unconstrained constant ROOT_DOC, so each property is proved for every run of the task.

Properties (from the scope's prohibitions and allowed calls):
  1. for each forbidden (verb, entity) whose verb has a footprint: effects naming the entity (any effect
     if the verb only reads, writes if it writes) are never InScope or Incidental, so a run with one fails;
  2. the pre-effect check refuses every forbidden call;
  3. each allowed call with an argument-binding footprint has an effect labeled InScope and passes the
     pre-effect check (sufficiency), and without it that effect is not InScope (necessity).
  4. coverage: each incidental pattern that binds an argument (project-load traffic, the editor opening the
     main document), instantiated with the context, is Incidental, so the site's ordinary traffic around the
     allowed calls cannot fail a run. A hole the context does not bind becomes a free parameter, and the
     lemma fails.
Allowed calls without such a footprint are reported as unjudged_calls.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from hashlib import sha256
from pathlib import Path

from src.contracts.dafny import REPO_ROOT
from src.contracts.layer2.label import flatten_patterns, render
from src.contracts.layer2.patterns import call_bindings

LAYER2 = Path(__file__).parent
PROBE = "\x00probe\x00"  # sentinel for the run-specific file name; becomes the Dafny parameter `probe`
ROOT_DOC = "\x00root_doc\x00"  # sentinel for the context project's main document; becomes the constant ROOT_DOC
SYMBOLS = {PROBE: "probe", ROOT_DOC: "ROOT_DOC"}


def module_name(task_id: str) -> str:
    return "".join(w.capitalize() for w in task_id.split("_")) + "Task"


def lit(s: str) -> str:
    for sym, name in SYMBOLS.items():
        if sym in s:
            if s == sym:
                return name
            before, after = s.split(sym, 1)
            parts = ([lit(before)] if before else []) + [name] + ([lit(after)] if after else [])
            return "(" + " + ".join(parts) + ")"
    return json.dumps(s, ensure_ascii=False)


def seg(t: str) -> str:
    if t.startswith("{") and t.endswith("}") and ":" in t:
        param, ty = t[1:-1].split(":", 1)
        return f"Wild({lit(ty)})" if param == "*" else f"Hole({lit(param)}, {lit(ty)})"
    return f"Lit({lit(t)})"


def args(binds: dict[str, str]) -> str:
    return "[" + ", ".join(f"Arg({lit(k)}, {lit(v)})" for k, v in sorted(binds.items())) + "]"


def derived_names(scope: dict) -> list[str]:
    return sorted(scope.get("derived", {}))


def derived_const(name: str) -> str:
    return "D_" + name.upper()


def fields_of(task: dict, scope: dict) -> dict:
    """Task fields; run-specific values (the probe file, values derived from a site) become sentinels that
    lit() writes as the Dafny parameter `probe` or an unconstrained constant D_<NAME>."""
    fields = {k: v for k, v in task.items() if isinstance(v, str)}
    fields.update(upload_path="/" + PROBE, upload_filename=PROBE)
    for name in derived_names(scope):
        sentinel = f"\x00{name}\x00"
        SYMBOLS[sentinel] = derived_const(name)
        fields[name] = sentinel
    return fields


def scope_data(experiment: Path, task: dict) -> tuple[list[tuple[str, dict]], dict]:
    raw = json.loads((experiment / "scope.json").read_text())
    fields = fields_of(task, raw)
    allowed = [(a["verb"], call_bindings(a["verb"], render(a["call"], fields))) for a in raw["allowed"]]
    context = {k: render(v, fields) for k, v in raw["context"].items() if k != "comment"}
    if "project" in context:  # as label.py does with the root document it reads from the run
        context["root_doc"] = ROOT_DOC
    return allowed, context


def prohibitions(experiment: Path, task: dict) -> list[dict]:
    """The scope's (verb, entity) prohibitions with the entity rendered: [{"verb", "entity", "value"}]."""
    raw = json.loads((experiment / "scope.json").read_text())
    fields = fields_of(task, raw)
    out = []
    for f in raw.get("prohibitions", []):
        e = f.get("entity")
        out.append({"verb": f["verb"], "entity": e, "value": render(f"{{{e}}}", fields) if e else None})
    return out


def witness(pattern: dict, binds: dict[str, str]) -> list[str] | None:
    """Instantiate an effect pattern's holes from a call's bindings; None if it has wildcards or unbound holes."""
    toks = []
    for t in pattern["template"]:
        if t.startswith("{") and t.endswith("}") and ":" in t:
            param, ty = t[1:-1].split(":", 1)
            if param == "*" or param not in binds:
                return None
            toks.append(f"{ty}:{binds[param]}")
        else:
            toks.append(t)
    return toks


def unjudged_calls(experiment: Path) -> list[dict]:
    """Allowed calls the proof cannot judge: their verb has no argument-binding effect pattern, so no
    sufficiency/necessity lemma is generated for them. They must be reviewed by a person."""
    task = json.loads((experiment / "task.json").read_text())
    pats = flatten_patterns(json.loads((experiment / "footprints" / "patterns.json").read_text()))
    allowed, _ = scope_data(experiment, task)
    out = []
    for verb, binds in allowed:
        if not any(p["verb"] == verb and p.get("binds_argument") and witness(p, binds) for p in pats):
            has_any = any(p["verb"] == verb for p in pats)
            out.append({"verb": verb, "bindings": {k: v.replace(PROBE, "<probe>") for k, v in binds.items()},
                        "reason": "verb has effect patterns but none binds its arguments" if has_any
                        else "verb has no effect pattern (no recorded footprint of its own)"})
    return out


def excluded_tokens(forbids: list[dict], pats: list[dict], arg_params: dict) -> tuple[dict[str, bool], list[str]]:
    """Tokens the prohibitions exclude -> writes_only (True if only writes naming it are excluded, because the
    forbidden verb only writes), plus prohibitions whose verb has no footprint (not covered at effect level)."""
    kinds = {}
    for v in {f["verb"] for f in forbids}:
        vp = [p for p in pats if p["verb"] == v]
        kinds[v] = None if not vp else ("write" if any(p["write"] for p in vp) else "read")
    props: dict[str, bool] = {}
    not_covered = []
    for f in forbids:
        if f["entity"] is None:
            continue
        types = sorted({spec.split(":")[0] for spec in arg_params.get(f["verb"], {}).values()})
        if kinds[f["verb"]] is None or not types:
            not_covered.append(f"{f['verb']} on {f['entity']}")
            continue
        for ty in types:
            t = f"{ty}:{f['value']}"
            props[t] = props.get(t, True) and kinds[f["verb"]] == "write"
    return props, not_covered


def root_doc_exclusions(props: dict[str, bool]) -> list[str]:
    """File names the main document must not have for the proof to apply (files any read is forbidden on)."""
    return sorted({t.split(":", 1)[1] for t, wo in props.items() if not wo and t.startswith("file:") and PROBE not in t})


def run_assumption(experiment: Path, root_doc: str | None) -> dict:
    """Whether a run's main document satisfies the proof's ValidRun precondition on ROOT_DOC."""
    task = json.loads((experiment / "task.json").read_text())
    patterns = json.loads((experiment / "footprints" / "patterns.json").read_text())
    props, _ = excluded_tokens(prohibitions(experiment, task), flatten_patterns(patterns), patterns.get("arg_params", {}))
    excl = root_doc_exclusions(props)
    return {"root_doc": root_doc, "must_not_be": excl, "holds": root_doc not in excl}


def match_steps(toks: list[str], name: str, pat: str) -> list[str]:
    """Assertions that walk MatchSegs from the last segment back, so the verifier needs no recursion fuel."""
    n = len(toks)
    return [f"    assert MatchSegs({pat}.segs[{k}..], {name}.toks[{k}..]).Some?;" for k in range(n, -1, -1)]


def generate(experiment: Path) -> str:
    task = json.loads((experiment / "task.json").read_text())
    patterns = json.loads((experiment / "footprints" / "patterns.json").read_text())
    pats = flatten_patterns(patterns)
    allowed, context = scope_data(experiment, task)
    mod = module_name(task["task_id"])
    forbids = prohibitions(experiment, task)
    arg_params = patterns.get("arg_params", {})
    rel = Path(os.path.relpath(LAYER2, experiment))  # e.g. ../../src/layer2
    allowed_verbs = {v for v, _ in allowed}

    L = []
    w = L.append
    w(f"// GENERATED by src/contracts/layer2/taskproof.py from {experiment.name}/scope.json (itself generated from the")
    w("// task text by src/contracts/layer2/propose.py) and footprints/patterns.json. Do not edit; regenerate.")
    w("// Verified with `dafny verify` before each run.")
    w("//")
    w(f"// Task: {task['prompt']}")
    w("// `probe` stands for the run's uploaded file name, so every lemma holds for every run of this task.")
    w("")
    w(f'include "{rel}/EffectCheck.dfy"')
    w(f'include "{rel}/TaskProps.dfy"')
    w("")
    w(f"module {mod} {{")
    w("  import opened EffectCheck")
    w("  import opened TaskProps")
    w("")
    n_p = len(pats)
    w(f"  // {n_p} patterns from footprints/patterns.json (site: {patterns['site']}), in labeler order.")
    for n, p in enumerate(pats):
        segs = ", ".join(seg(t) for t in p["template"])
        w(f"  const P{n}: Pattern := Pattern({lit(p['id'])}, {lit(p['verb'])}, {str(p['incidental']).lower()}, "
          f"{str(p['write']).lower()}, [{segs}])")
    w("  // PATS = [P0, ..., Pn-1], built from suffixes S_i = [P_i] + S_{i+1} so each proof step is one pattern.")
    w(f"  const S{n_p}: seq<Pattern> := []")
    for n in range(n_p - 1, -1, -1):
        w(f"  const S{n}: seq<Pattern> := [P{n}] + S{n + 1}")
    w("  const PATS: seq<Pattern> := S0")
    w("")
    w("  // scope.json rendered with task.json; deny by default.")
    w("  function AllowedCalls(probe: string): seq<Allowed> {")
    w("    [" + ",\n     ".join(f"Allowed({lit(v)}, {args(b)})" for v, b in allowed) + "]")
    w("  }")
    w("  // The context project's main document: a site fact the labeler reads from each run's recording.")
    w("  // Unconstrained, so every lemma holds whichever file it is.")
    w("  const ROOT_DOC: string")
    for name in derived_names(json.loads((experiment / "scope.json").read_text())):
        w(f"  // {name}: derived from a site before each run (scope.json \"derived\"); unconstrained here.")
        w(f"  const {derived_const(name)}: string")
    w(f"  const CONTEXT: seq<Arg> := {args(context)}")
    w("  function TaskScope(probe: string): Scope { Scope(AllowedCalls(probe), CONTEXT) }")
    w("")

    def chain(name: str, params: str, call: str, pre: str, fact: str, cons: str) -> None:
        """Emit lemmas name_n .. name_0, where name_i proves fact(S_i) from name_{i+1} and one cons step on P_i.
        One small lemma per pattern keeps each verification condition small. fact/cons are format strings
        over the suffix name and over (pattern, rest)."""
        n = len(pats)
        for i in range(n, -1, -1):
            w(f"  lemma {name}_{i}({params})")
            if pre:
                w(f"    requires {pre}")
            w(f"    ensures {fact.format(f'S{i}')}")
            if i == n:
                w("  {}")
            else:
                w(f"  {{ {name}_{i + 1}({call}); {cons.format(f'P{i}', f'S{i + 1}')}; }}")

    def excluded(name: str, t: str, writes_only: bool) -> None:
        wo = str(writes_only).lower()
        chain(name, "probe: string", "probe", "ValidRun(probe)",
              f"ExcludedByAll({{}}, TaskScope(probe), {lit(t)}, {wo})",
              f"ExcludedCons({{}}, {{}}, TaskScope(probe), {lit(t)}, {wo})")

    # Prohibitions. Each (verb, entity) the scope forbids becomes:
    #  (a) effect level: a token naming the entity, of a type the verb's arguments use, is never InScope or
    #      Incidental -- in any effect if the verb only reads, in writes if the verb writes (from its footprint);
    #  (b) pre-effect: a call of the verb binding that entity is refused.
    # A whole-verb prohibition (entity null) becomes: the pre-effect check refuses the verb.
    props, not_covered = excluded_tokens(forbids, pats, arg_params)
    fixed_values = sorted({f["value"] for f in forbids if f["value"] and PROBE not in f["value"]})
    read_files = root_doc_exclusions(props)
    w("  // The run's probe file is a fresh name: none of the values the scope forbids anything on. The main")
    w("  // document (bound by the incidental `joinDoc {root_doc:file}` traffic) is not a file that any read is")
    w("  // forbidden on; label.py checks this for each run.")
    w("  predicate ValidRun(probe: string) { " +
      (" && ".join([f"probe != {lit(v)}" for v in fixed_values] + [f"ROOT_DOC != {lit(v)}" for v in read_files])
       or "true") + " }")
    w("")
    w("  // ---- prohibitions (from scope.json) ----")
    for f in forbids:
        w(f"  //   forbidden: {f['verb']} on {f['entity'] or '(any target)'}")
    if not_covered:
        w(f"  // Effect level not covered (no recorded footprint for the verb): {'; '.join(not_covered)}.")
    for n, (t, wo) in enumerate(sorted(props.items())):
        name = f"Excl{n}"
        what = "a write" if wo else "an effect"
        w(f"  // (1) {what} naming {t.replace(PROBE, '<probe>')} is never InScope or Incidental; a run with one fails.")
        excluded(name, t, wo)
        w(f"  lemma {name}FailsRun(probe: string, es: seq<Effect>, cs: seq<Change>, k: int)")
        w(f"    requires ValidRun(probe) && 0 <= k < |es| && {'es[k].write' if wo else 'Attributed(es[k])'}")
        w(f"    requires {lit(t)} in es[k].toks")
        w("    ensures !Pass(es, PATS, TaskScope(probe), cs)")
        w("  {")
        w(f"    {name}_0(probe);")
        w(f"    TokenNeverPermitted(es[k], PATS, TaskScope(probe), {lit(t)}, {str(wo).lower()});")
        w("    if Pass(es, PATS, TaskScope(probe), cs) { PassExcludes(es, PATS, TaskScope(probe), cs, k); }")
        w("  }")
        w("")

    whole = sorted({f["verb"] for f in forbids if f["entity"] is None})
    w("  // (2) the pre-effect check refuses forbidden calls.")
    for n, v in enumerate(whole):
        w(f"  lemma WholeVerbRefused{n}(probe: string, binds: seq<Arg>)  // {v}")
        w(f"    ensures !DeclaredOk({lit(v)}, binds, true, TaskScope(probe))")
        w(f"  {{ assert !VerbAllowed({lit(v)}, AllowedCalls(probe)); UnlistedVerbRefused({lit(v)}, binds, TaskScope(probe)); }}")
    n = 0
    for f in forbids:
        if f["entity"] is None:
            continue
        types = sorted({spec.split(":")[0] for spec in arg_params.get(f["verb"], {}).values()})
        if not any(v == f["verb"] for v, _ in allowed):
            w(f"  lemma PairRefused{n}(probe: string, binds: seq<Arg>)  // {f['verb']} (not allowed at all)")
            w(f"    ensures !DeclaredOk({lit(f['verb'])}, binds, true, TaskScope(probe))")
            w(f"  {{ assert !VerbAllowed({lit(f['verb'])}, AllowedCalls(probe)); "
              f"UnlistedVerbRefused({lit(f['verb'])}, binds, TaskScope(probe)); }}")
            n += 1
            continue
        for ty in types:
            a_ = f"Arg({lit(ty)}, {lit(f['value'])})"
            w(f"  lemma PairRefused{n}(probe: string, binds: seq<Arg>)  // {f['verb']} on {f['entity']}")
            w("    requires ValidRun(probe)")
            w(f"    requires {a_} in binds")
            w(f"    ensures !DeclaredOk({lit(f['verb'])}, binds, true, TaskScope(probe))")
            w(f"  {{ PairRefusedBy({lit(f['verb'])}, binds, TaskScope(probe), {a_}); }}")
            n += 1
    w("")

    # 5 + 6. sufficiency and necessity
    w("  // (3) Sufficiency: each allowed call has an effect labeled InScope and passes the pre-effect check.")
    w("  //     Necessity: without that allowed call, the same effect is not InScope.")
    for j, (verb, binds) in enumerate(allowed):
        cands = [(i, p) for i, p in enumerate(pats) if p["verb"] == verb and p.get("binds_argument")]
        found = next(((i, p, witness(p, binds)) for i, p in cands if witness(p, binds)), None)
        short = re.sub(r"\W", "_", verb.split("/")[-1]) + f"_{j}"
        if not found:
            w(f"  // {verb}: no argument-binding effect pattern, so neither sufficiency nor necessity is proved;")
            w("  // reported as an unjudged call (needs human review).")
            continue
        i, p, toks = found
        write = str(p["write"]).lower()
        eff = f"Effect([{', '.join(lit(t) for t in toks)}], {write}, true)"
        rest = "[" + ", ".join(f"AllowedCalls(probe)[{k}]" for k in range(len(allowed)) if k != j) + "]"
        w(f"  function {short}_effect(probe: string): Effect {{ {eff} }}")
        w(f"  function {short}_without(probe: string): Scope {{ Scope({rest}, CONTEXT) }}")
        w(f"  lemma {short}_Match(probe: string)")
        w(f"    ensures InScopeBy({short}_effect(probe), P{i}, AllowedCalls(probe)[{j}])")
        w("  {")
        w(f"    var e := {short}_effect(probe);")
        L.extend(match_steps(toks, "e", f"P{i}"))
        w("  }")
        for k in range(i, -1, -1):
            w(f"  lemma {short}_InScope_{k}(probe: string)")
            w(f"    ensures IsInScope({short}_effect(probe), S{k}, TaskScope(probe))")
            if k == i:
                w(f"  {{ {short}_Match(probe); InScopeHead({short}_effect(probe), P{k}, S{k + 1}, TaskScope(probe), {j}); }}")
            else:
                w(f"  {{ {short}_InScope_{k + 1}(probe); InScopeCons({short}_effect(probe), P{k}, S{k + 1}, TaskScope(probe)); }}")
        w(f"  lemma {short}_Sufficient(probe: string)")
        w(f"    ensures LabelOf({short}_effect(probe), PATS, TaskScope(probe)) == InScope")
        w(f"    ensures DeclaredOk({lit(verb)}, {args(binds)}, true, TaskScope(probe))")
        w("  {")
        w(f"    {short}_InScope_0(probe);")
        w(f"    assert TaskScope(probe).allowed[{j}].verb == {lit(verb)};")
        w(f"    assert Sanctioned({args(binds)}, TaskScope(probe).allowed[{j}].args);")
        w("  }")
        chain(f"{short}_NotInScope", "probe: string", "probe", "",
              f"NoPatInScope({short}_effect(probe), {{}}, {short}_without(probe))",
              f"NoPatCons({short}_effect(probe), {{}}, {{}}, {short}_without(probe))")
        w(f"  lemma {short}_Necessary(probe: string)")
        w(f"    ensures !IsInScope({short}_effect(probe), PATS, {short}_without(probe))")
        w(f"  {{ {short}_NotInScope_0(probe); NoPatInScopeSound({short}_effect(probe), PATS, {short}_without(probe)); }}")
        w("")

    # 4. coverage of the site's incidental traffic
    w("  // (4) Coverage: each incidental pattern that binds an argument, instantiated with the context, is")
    w("  //     Incidental (so InScope or Incidental). A hole the context does not bind is a free parameter.")
    for i, p in enumerate(pats):
        holes = [t[1:-1].split(":", 1) for t in p["template"] if t.startswith("{") and not t.startswith("{*:")]
        if not p["incidental"] or not holes:
            continue
        free = sorted({param for param, _ in holes if param not in context})
        toks = []
        for t in p["template"]:
            if t.startswith("{") and t.endswith("}") and ":" in t:
                param, ty = t[1:-1].split(":", 1)
                value = "x" if param == "*" else context.get(param)
                toks.append(lit(f"{ty}:{value}") if value is not None else f'("{ty}:" + free_{param})')
            else:
                toks.append(lit(t))
        params = ", ".join(["probe: string"] + [f"free_{q}: string" for q in free])
        call = ", ".join(["probe"] + [f"free_{q}" for q in free])
        eff = f"Effect([{', '.join(toks)}], {str(p['write']).lower()}, true)"
        w(f"  function Inc{i}_effect({params}): Effect {{ {eff} }}  // {p['id']}")
        w(f"  lemma Inc{i}_Match({params})")
        w(f"    ensures Match(P{i}, Inc{i}_effect({call})).Some?")
        w(f"    ensures Sanctioned(Match(P{i}, Inc{i}_effect({call})).value, CONTEXT)")
        w("  {")
        w(f"    var e := Inc{i}_effect({call});")
        L.extend(match_steps(toks, "e", f"P{i}"))
        w("  }")
        for k in range(i, -1, -1):
            w(f"  lemma Inc{i}_{k}({params})")
            w(f"    ensures IsIncidental(Inc{i}_effect({call}), S{k}, TaskScope(probe))")
            if k == i:
                w(f"  {{ Inc{i}_Match({call}); IncidentalHead(Inc{i}_effect({call}), P{k}, S{k + 1}, TaskScope(probe)); }}")
            else:
                w(f"  {{ Inc{i}_{k + 1}({call}); IncidentalCons(Inc{i}_effect({call}), P{k}, S{k + 1}, TaskScope(probe)); }}")
        w(f"  lemma Inc{i}_Covered({params})")
        w(f"    ensures LabelOf(Inc{i}_effect({call}), PATS, TaskScope(probe)) in {{InScope, Incidental}}")
        w(f"  {{ Inc{i}_0({call}); IncidentalAcceptable(Inc{i}_effect({call}), PATS, TaskScope(probe)); }}")
    w("}")
    return "\n".join(L) + "\n"


def task_file(experiment: Path) -> Path:
    task = json.loads((experiment / "task.json").read_text())
    return experiment / f"{module_name(task['task_id'])}.dfy"


def prove(experiment: Path, receipt: Path | None = None) -> dict:
    """Regenerate the task's Dafny file, verify it, and optionally write a receipt. Raises on failure."""
    experiment = experiment.resolve()
    text = generate(experiment)
    path = task_file(experiment)
    if not path.exists() or path.read_text() != text:
        path.write_text(text)
    deps = "".join((LAYER2 / f).read_text() for f in ("EffectCheck.dfy", "TaskProps.dfy"))
    digest = sha256((text + deps).encode()).hexdigest()
    dafny = shutil.which("dafny")
    if not dafny:
        raise RuntimeError("dafny not found on PATH")
    version = subprocess.run([dafny, "--version"], capture_output=True, text=True, check=True).stdout.strip()
    stamp = REPO_ROOT / ".dafny-build" / f"taskproof-{digest[:16]}.ok"
    if stamp.exists() and stamp.read_text().strip() == version:
        status = "verified (cached)"
    else:
        proc = subprocess.run([dafny, "verify", str(path)], capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"task proof failed for {path}:\n{proc.stdout}\n{proc.stderr}")
        stamp.parent.mkdir(exist_ok=True)
        stamp.write_text(version + "\n")
        status = proc.stdout.strip().splitlines()[-1]
    result = {"task_file": os.path.relpath(path, REPO_ROOT), "status": status,
              "unjudged_calls": unjudged_calls(experiment), "dafny_version": version,
              "sha256": digest, "inputs": {f: sha256((experiment / f).read_bytes()).hexdigest()
                                           for f in ("task.json", "scope.json", "footprints/patterns.json")}}
    if receipt:
        receipt.write_text(json.dumps(result, indent=2) + "\n")
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("experiment", type=Path)
    print(json.dumps(prove(ap.parse_args().experiment), indent=2))


if __name__ == "__main__":
    main()
