"""Translate a natural-language task into a typed, user-approvable subtask plan (`plan.json`).

    .venv/bin/python -m src.contracts.layer2.propose experiments/kc-tax-draft
    .venv/bin/python -m src.contracts.layer2.propose experiments/kc-tax-draft --approve-only
    .venv/bin/python -m src.contracts.layer2.propose experiments/kc-tax-draft --approve-only --review

Works directly from raw natural-language prompts (with or without legacy `{placeholder}` fields):
  1. Loads relevant site catalogs from `src/contracts/catalog.py` (`verbs/registry_index.json`).
  2. Round 1 (`need__<verb>`): identifies the minimal set of WebVerbs needed for the user's intent.
  3. Round 2 (`param__<verb>__<arg>`): binds each parameter to a concrete prompt literal, a
     read-only upstream verb result field (`derived`), or its schema default; suggests it as `free`
     (the agent chooses the value at runtime); or leaves it `unspecified`, which means the call must
     omit it. Only text, string-list, and exact-kind parameters can be free.
  4. Records `arg_kinds` for bound parameters and `free_args`, orders subtasks topologically,
     validates against `PlanContract.dfy`, and prints `approval_summary` (bound and free arguments).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import heapq
import json
import os
from pathlib import Path
import re
import subprocess
from typing import Any

from src.contracts import catalog
from src.contracts.dafny import REPO_ROOT
from src.contracts.layer2.verify import PlanChecker, free_arg_names, render_template

CODEX_HOME = Path(os.environ.get("EXPERIMENT_CODEX_HOME", str(Path.home() / ".codex-nyu")))
MODEL = os.environ.get("EXPERIMENT_CODEX_MODEL", "gpt-6-sol")
EFFORT = os.environ.get("EXPERIMENT_CODEX_EFFORT", "medium")

INSTRUCTIONS = """You translate a natural-language browser task into the minimal sequence of typed
subtasks needed to complete it. Use only the task text and the action catalog in STATE below; do not
use tools.

For boolean (`noul`) questions, set `answer` to true or false and `confidence` in [0, 1].
For parameter-binding questions:
  - Choose `source: "literal"` ONLY when the task prompt explicitly specifies a concrete value for
    that parameter (an address, email address, query keyword, list/document name, URL, etc.). Set
    `literal_value_json` to the valid JSON encoding of that literal (e.g. `"8836 NE 150th St"` or
    `["mike_c@gmail.com"]`).
  - Choose `source: "result__..."` when the value comes from the output field of an upstream
    read-only verb selected for the task, and set `literal_value_json` to `""`.
  - Choose `source: "default"` when the task relies on the parameter's schema default, and set
    `literal_value_json` to `""`. The agent's call must then pass exactly that default value.
  - Choose `source: "free"` (when offered) only when the agent must compose the value at runtime,
    such as a drafted email's `subject` or `body` summarizing retrieved data, and set
    `literal_value_json` to `""`. The agent may then pass any value for it.
  - Choose `source: "unspecified"` whenever the task does not need this parameter at all, and set
    `literal_value_json` to `""`. The agent's call must then omit it entirely.
Every parameter that is not bound (literal, result, default) or free is forbidden in the call."""

# Only parameters whose values are free-form content can be left to the agent. Recipients, URLs,
# addresses, and compact identifiers select a target or destination and must be bound or omitted.
FREE_ABLE_KINDS = frozenset({"text", "string_list", "exact"})


def param_kind(meta: catalog.VerbMeta, param: str) -> str:
    return meta.arg_kinds.get(param) or catalog.infer_arg_kind(param, meta.request_schema.get(param))


def check_free_arg(meta: catalog.VerbMeta, param: str, bound: dict[str, Any]) -> None:
    """Refuse a FREE suggestion for a parameter that is bound or whose kind is not free-able."""
    if param not in meta.request_schema:
        raise ValueError(f"{meta.verb_id}.{param}: free argument is not a parameter of the verb")
    if param in bound:
        raise ValueError(f"{meta.verb_id}.{param}: a parameter cannot be both bound and free")
    kind = param_kind(meta, param)
    if kind not in FREE_ABLE_KINDS:
        raise ValueError(f"{meta.verb_id}.{param}: {kind} parameters must be bound or omitted, never free")


def _slug_map(verb_ids: list[str]) -> dict[str, str]:
    """Build stable unique identifiers for `verb_ids` across single or multi-site catalogs."""
    short_counts: dict[str, int] = {}
    for vid in verb_ids:
        short = vid.rsplit("/", 1)[-1]
        short_counts[short] = short_counts.get(short, 0) + 1
    out: dict[str, str] = {}
    for vid in verb_ids:
        short = vid.rsplit("/", 1)[-1]
        out[vid] = short if short_counts[short] == 1 else re.sub(r"[^A-Za-z0-9_]", "_", vid)
    return out


def catalog_entry_dict(meta: catalog.VerbMeta) -> dict[str, Any]:
    """Convert a `VerbMeta` to the concise `{summary, description, params, results}` view."""
    params = {}
    for p, spec in meta.request_schema.items():
        ptype = spec.get("type", "string")
        norm_type = "list" if ptype == "array" else ptype
        detail = f"{p} ({norm_type}"
        if "enum" in spec:
            detail += f", enum={spec['enum']}"
        if "default" in spec:
            detail += f", default={spec['default']!r}"
        detail += ")"
        params[p] = {
            "type": norm_type,
            "required": "default" not in spec,
            "text": detail,
        }
    return {
        "summary": meta.summary,
        "description": " ".join(meta.description.split()),
        "params": params,
        "results": catalog.scalar_result_fields(meta),
    }


def load_catalog_dict(site: str) -> dict[str, dict[str, Any]]:
    """Build `{verb_id: {summary, description, params, results}}` backed by `catalog.py`."""
    return {
        vid: catalog_entry_dict(meta)
        for vid, meta in catalog.catalog_verbs(site).items()
    }


# Public name preserved for callers inspecting parsed verb catalog summaries.
catalog_summary = load_catalog_dict


def entities(task: dict[str, Any]) -> dict[str, str]:
    """Option key -> description for each `{placeholder}` in `task['prompt']`, plus `unspecified`."""
    opts = {
        name: f"'{task[name]}' as named in the task placeholder"
        for name in re.findall(r"\{(\w+)\}", task["prompt"])
        if name in task
    }
    opts["unspecified"] = "the task does not determine this value (or agent composes it at runtime)"
    return opts


def shown_prompt(task: dict[str, Any]) -> str:
    fields = {k: str(v) for k, v in task.items() if isinstance(v, (str, int, float, bool))}
    return render_template(task["prompt"], fields)


def schema(questions: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Build strict JSON Schema matching question types (`noul`, `choice`, `param`)."""
    props: dict[str, Any] = {}
    for name, q in questions.items():
        qtype = q["type"]
        if qtype == "noul":
            props[name] = {
                "type": "object",
                "additionalProperties": False,
                "required": ["answer", "confidence"],
                "properties": {
                    "answer": {"type": "boolean"},
                    "confidence": {"type": "number"},
                },
            }
        elif qtype == "param":
            props[name] = {
                "type": "object",
                "additionalProperties": False,
                "required": ["source", "literal_value_json", "confidence"],
                "properties": {
                    "source": {"type": "string", "enum": list(q["criteria"])},
                    "literal_value_json": {"type": "string"},
                    "confidence": {"type": "number"},
                },
            }
        else:
            props[name] = {
                "type": "object",
                "additionalProperties": False,
                "required": ["answer", "confidence"],
                "properties": {
                    "answer": {"type": "string", "enum": list(q["criteria"])},
                    "confidence": {"type": "number"},
                },
            }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": list(props),
        "properties": props,
    }


def run_codex_structured(
    instructions: str,
    state: dict[str, Any],
    payload: dict[str, Any],
    json_schema: dict[str, Any],
    out_dir: Path,
    *,
    label: str = "QUESTIONS",
    extra_sections: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Invoke tool-free `codex exec` with a strict JSON output schema and return parsed output + usage."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "schema.json").write_text(json.dumps(json_schema, indent=1) + "\n", encoding="utf-8")
    parts = [instructions, "", "STATE:", json.dumps(state, indent=1)]
    if extra_sections:
        for heading, content in extra_sections.items():
            parts.extend(["", f"{heading}:", content if isinstance(content, str) else json.dumps(content, indent=1)])
    parts.extend(["", f"{label}:", json.dumps(payload, indent=1), ""])
    prompt = "\n".join(parts)
    (out_dir / "prompt.txt").write_text(prompt, encoding="utf-8")
    cmd = [
        "codex", "exec", "--ignore-user-config", "--skip-git-repo-check", "--json", "--ephemeral",
        "--sandbox", "read-only", "--model", MODEL, "-c", f"model_reasoning_effort={json.dumps(EFFORT)}",
        "-c", 'approval_policy="never"', "-c", 'web_search="disabled"', "-c", "features.shell_tool=false",
        "-c", "features.standalone_web_search=false", "-c", "features.search_tool=false",
        "-c", "features.apps=false",
        "--output-schema", str(out_dir / "schema.json"),
        "--output-last-message", str(out_dir / "final_message.txt"), "-",
    ]
    proc = subprocess.run(
        cmd,
        input=prompt,
        capture_output=True,
        text=True,
        timeout=1800,
        env={**os.environ, "CODEX_HOME": str(CODEX_HOME)},
        cwd=out_dir,
    )
    (out_dir / "events.jsonl").write_text(proc.stdout, encoding="utf-8")
    (out_dir / "stderr.txt").write_text(proc.stderr, encoding="utf-8")
    if proc.returncode != 0:
        raise RuntimeError(f"codex exec failed ({proc.returncode}); see {out_dir}/stderr.txt")
    raw = json.loads((out_dir / "final_message.txt").read_text(encoding="utf-8"))
    usage = [
        json.loads(line).get("usage")
        for line in proc.stdout.splitlines()
        if line.strip().startswith("{") and json.loads(line).get("type") == "turn.completed"
    ]
    return {"raw": raw, "model": f"{MODEL} (reasoning {EFFORT}, codex exec)", "usage": usage}


def ask(
    state: dict[str, Any],
    questions: dict[str, dict[str, Any]],
    out_dir: Path,
    *,
    instructions: str = INSTRUCTIONS,
) -> dict[str, Any]:
    """Ask Codex all structured plan questions in one tool-free `codex exec` invocation."""
    res = run_codex_structured(instructions, state, questions, schema(questions), out_dir)
    raw = res["raw"]
    answers: dict[str, Any] = {}
    for name, q in questions.items():
        qtype = q["type"]
        c = max(0.0, min(1.0, float(raw[name]["confidence"])))
        if qtype == "noul":
            a = bool(raw[name]["answer"])
            answers[name] = {"type": "noul", "noul": round(c if a else 1 - c, 4)}
        elif qtype == "param":
            answers[name] = {
                "type": "param",
                "source": raw[name]["source"],
                "literal_value_json": raw[name]["literal_value_json"],
                "confidence": c,
            }
        else:
            answers[name] = {"type": "choice", "choice": raw[name]["answer"], "confidence": c}
    return {"answers": answers, "model": res["model"], "usage": res["usage"]}


def _subtask_priority(st: dict[str, Any], idx: int) -> tuple[int, int]:
    """Order read-only subtasks before mutating ones on topological ties, preserving input order."""
    meta = catalog.get_verb(st.get("verb", ""))
    is_ro = True if meta is None else meta.read_only
    return (0 if is_ro else 1, idx)


def order_subtasks(subtasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Topologically sort subtasks so producers always precede consumers (read-only first on ties)."""
    producer_of: dict[str, int] = {}
    for idx, st in enumerate(subtasks):
        for key in st.get("produces", []):
            if key in producer_of:
                raise ValueError(f"Duplicate producer for derived field {key!r}")
            producer_of[key] = idx

    in_degree = [0] * len(subtasks)
    dependents: list[list[int]] = [[] for _ in subtasks]
    for idx, st in enumerate(subtasks):
        seen_deps: set[int] = set()
        for key in st.get("consumes", []):
            if key not in producer_of:
                raise ValueError(f"Subtask {st['verb']!r} consumes {key!r}, which no subtask produces")
            dep = producer_of[key]
            if dep == idx:
                raise ValueError(f"Subtask {st['verb']!r} cannot both consume and produce {key!r}")
            if dep not in seen_deps:
                seen_deps.add(dep)
                dependents[dep].append(idx)
                in_degree[idx] += 1

    ready = [(_subtask_priority(subtasks[idx], idx), idx) for idx, deg in enumerate(in_degree) if deg == 0]
    heapq.heapify(ready)
    ordered: list[dict[str, Any]] = []
    while ready:
        _, idx = heapq.heappop(ready)
        ordered.append(subtasks[idx])
        for nxt in dependents[idx]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                heapq.heappush(ready, (_subtask_priority(subtasks[nxt], nxt), nxt))
    if len(ordered) != len(subtasks):
        raise ValueError("Cycle detected in subtask dataflow dependencies")
    return ordered


def _parse_literal_value(
    raw_json: str,
    schema_entry: dict[str, Any],
    verb_id: str,
    param: str,
) -> Any:
    try:
        val = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{verb_id}.{param}: malformed literal_value_json {raw_json!r}: {exc}") from exc

    expected_type = schema_entry.get("type", "string")
    if expected_type == "array":
        if isinstance(val, str):
            val = [val]
        elif not isinstance(val, list):
            raise ValueError(f"{verb_id}.{param}: expected JSON array or string, got {type(val).__name__}")
        item_type = (schema_entry.get("items") or {}).get("type", "string")
        if item_type == "string" and not all(isinstance(x, str) for x in val):
            raise ValueError(f"{verb_id}.{param}: array items must all be strings")
        return val
    if expected_type == "string":
        if not isinstance(val, str):
            raise ValueError(f"{verb_id}.{param}: expected JSON string, got {type(val).__name__}")
        if "enum" in schema_entry and val not in schema_entry["enum"]:
            raise ValueError(f"{verb_id}.{param}: {val!r} not in allowed enum {schema_entry['enum']}")
        return val
    if expected_type == "integer":
        if not isinstance(val, int) or isinstance(val, bool):
            raise ValueError(f"{verb_id}.{param}: expected JSON integer, got {type(val).__name__}")
        return val
    if expected_type == "number":
        if not isinstance(val, (int, float)) or isinstance(val, bool):
            raise ValueError(f"{verb_id}.{param}: expected JSON number, got {type(val).__name__}")
        return val
    if expected_type == "boolean":
        if not isinstance(val, bool):
            raise ValueError(f"{verb_id}.{param}: expected JSON boolean, got {type(val).__name__}")
        return val
    return val


def format_approval_summary(plan: dict[str, Any]) -> str:
    """Render a concise human-readable plan summary for user review before approval."""
    status = f"APPROVED ({plan.get('approved_at') or 'timestamp unset'})" if plan.get("approved") else "PENDING USER APPROVAL"
    lines = [
        f"Task Plan: {plan['task_id']} [{status}]",
        f"Intent:    {plan['prompt']}",
        f"Origins:   {', '.join(plan.get('allowed_origins', []))}",
        "",
        "Proposed Subtasks:",
    ]
    for idx, st in enumerate(plan.get("subtasks", []), start=1):
        args_str = ", ".join(f"{k}={v!r}" for k, v in (st.get("args") or {}).items())
        free = st.get("free_args") or []
        if free:
            args_str = f"{args_str}; agent chooses: {', '.join(free)}" if args_str else f"agent chooses: {', '.join(free)}"
        flow = []
        if st.get("consumes"):
            flow.append(f"consumes {', '.join(st['consumes'])}")
        if st.get("produces"):
            flow.append(f"produces {', '.join(st['produces'])}")
        suffix = f"  [{'; '.join(flow)}]" if flow else ""
        summary_line = f" - {st['summary']}" if st.get("summary") else ""
        lines.append(f"  {idx}. {st['verb']}({args_str}){summary_line}{suffix}")
    if plan.get("derived"):
        lines.append("")
        lines.append("Derived Inputs (resolved by host oracle before agent execution):")
        for key, spec in sorted(plan["derived"].items()):
            lines.append(f"  - {key} <- {spec['verb']}({spec.get('args', {})}).{spec['field']}")
    lines.append("")
    lines.append(
        "Policy: deny-by-default — any verb or tool call not matching one of these subtasks is "
        "blocked: every bound argument must have its value, the agent may choose only the listed "
        "free arguments, and every other argument must be omitted."
    )
    return "\n".join(lines)


def _catalogs_for_task(task: dict[str, Any]) -> list[str]:
    if task.get("catalogs"):
        return list(task["catalogs"])
    if task.get("site"):
        return [task["site"].split("//")[-1].replace("www.", "").replace(".", "_")]
    raise ValueError("task.json must include `catalogs` or `site`")


def propose(experiment: Path) -> dict[str, Any]:
    """Propose an unapproved subtask plan from `task.json` and the WebVerbs catalog."""
    task = json.loads((experiment / "task.json").read_text(encoding="utf-8"))
    sites = _catalogs_for_task(task)
    verb_metas: dict[str, catalog.VerbMeta] = {}
    for site in sites:
        verb_metas.update(catalog.catalog_verbs(site))
    if not verb_metas:
        raise ValueError(f"No verbs found for catalogs {sites!r}")

    verbs = {vid: catalog_entry_dict(meta) for vid, meta in verb_metas.items()}
    slug_of = _slug_map(list(verb_metas))
    placeholder_opts = entities(task)
    origins = task.get("origins") or ([task["site"]] if task.get("site") else [])
    state = {
        "task": shown_prompt(task),
        "sites": origins,
        "available_actions": {v: c["description"] for v, c in verbs.items()},
    }

    q1 = {
        f"need__{slug_of[v]}": {
            "type": "noul",
            "instructions": f"To complete the task, must the agent perform this action at least once: {c['summary']}?",
            "criteria": {
                "true": "the task cannot be completed without this action",
                "false": "the task can be completed without this action",
            },
        }
        for v, c in verbs.items()
    }
    scratch_root = REPO_ROOT / ".local" / "proposals" / task["task_id"]
    r1 = ask(state, q1, scratch_root / "plan-round1")
    a1 = r1["answers"]
    needed = [v for v in verbs if a1[f"need__{slug_of[v]}"]["noul"] >= 0.5]

    q2: dict[str, dict[str, Any]] = {}
    choice_meta: dict[str, dict[str, tuple[str, Any]]] = {}
    for v in needed:
        meta = verb_metas[v]
        # Only read-only verbs can serve as pre-run `derived` host oracle lookups.
        results: dict[str, str] = {}
        local_map: dict[str, tuple[str, Any]] = {
            "unspecified": ("unspecified", None),
            "literal": ("literal", None),
        }
        for k, desc in placeholder_opts.items():
            if k != "unspecified":
                local_map[k] = ("placeholder", f"{{{k}}}")

        for u in needed:
            if u == v or not verb_metas[u].read_only:
                continue
            u_slug = slug_of[u]
            for f in catalog.scalar_result_fields(verb_metas[u]):
                ckey = f"result__{u_slug}__{f}"
                results[ckey] = f"the '{f}' value returned by read-only action '{verbs[u]['summary']}'"
                local_map[ckey] = ("derived", (u, f, f"{u_slug}__{f}"))

        for p, spec in meta.request_schema.items():
            qname = f"param__{slug_of[v]}__{p}"
            p_map = dict(local_map)
            criteria: dict[str, str] = {
                "unspecified": "the task does not need this parameter; the agent's call must omit it",
                "literal": "a concrete literal explicitly specified in the task prompt (set literal_value_json)",
                **{k: d for k, d in placeholder_opts.items() if k != "unspecified"},
                **results,
            }
            if "default" in spec and spec["default"] is not None:
                criteria["default"] = f"the documented schema default value ({spec['default']!r})"
                p_map["default"] = ("default", spec["default"])
            if param_kind(meta, p) in FREE_ABLE_KINDS:
                criteria["free"] = "the agent composes this value at runtime (e.g. a drafted message's text)"
                p_map["free"] = ("free", None)
            schema_hint = json.dumps(spec)
            q2[qname] = {
                "type": "param",
                "instructions": (
                    f"For the action '{verbs[v]['summary']}', choose `source` for parameter '{p}' "
                    f"(schema: {schema_hint}). If choosing 'literal', set `literal_value_json` to the "
                    f"JSON-encoded literal value from the task prompt; otherwise set `literal_value_json` to ''."
                ),
                "criteria": criteria,
            }
            choice_meta[qname] = p_map

    r2 = ask(state, q2, scratch_root / "plan-round2") if q2 else {"answers": {}, "model": r1.get("model"), "usage": []}
    a2 = r2["answers"]

    subtasks: list[dict[str, Any]] = []
    derived: dict[str, dict[str, Any]] = {}
    for v in needed:
        meta = verb_metas[v]
        call: dict[str, Any] = {}
        free_args: list[str] = []
        consumes: list[str] = []
        for p, spec in meta.request_schema.items():
            qname = f"param__{slug_of[v]}__{p}"
            ans = a2.get(qname)
            if ans is None:
                continue
            src = ans["source"]
            if src not in choice_meta[qname]:
                raise ValueError(f"{v}.{p}: source {src!r} is not offered for this parameter")
            kind, payload = choice_meta[qname][src]
            if kind == "unspecified":
                continue
            if kind == "free":
                free_args.append(p)
                continue
            if kind == "literal":
                call[p] = _parse_literal_value(ans["literal_value_json"], spec, v, p)
            elif kind == "default":
                call[p] = payload
            elif kind == "placeholder":
                val = payload
                call[p] = [val] if spec.get("type") == "array" else val
            elif kind == "derived":
                src_verb, field, key = payload
                if not verb_metas[src_verb].read_only:
                    raise ValueError(f"Derived field {key!r} cannot come from non-read-only verb {src_verb!r}")
                placeholder = f"{{{key}}}"
                call[p] = [placeholder] if spec.get("type") == "array" else placeholder
                if key not in consumes:
                    consumes.append(key)
                derived[key] = {"verb": src_verb, "field": field}

        for p in free_args:
            check_free_arg(meta, p, call)

        arg_kinds = {
            k: meta.arg_kinds.get(k, catalog.infer_arg_kind(k, None))
            for k in call
        }
        subtasks.append({
            "verb": v,
            "summary": meta.summary,
            "args": call,
            **({"arg_kinds": arg_kinds} if arg_kinds else {}),
            "free_args": free_args,
            "consumes": consumes,
            "produces": [],
        })

    for st in subtasks:
        st["produces"] = sorted(k for k, d in derived.items() if d["verb"] == st["verb"])
    ordered_subtasks = order_subtasks(subtasks)

    # Wire `derived` args and keep `derived` ordered to match the topological subtask order.
    # Keyed by produced field, not verb, so two subtasks sharing a verb never overwrite each other's args.
    producer_args = {key: st["args"] for st in ordered_subtasks for key in st.get("produces", [])}
    ordered_derived: dict[str, dict[str, Any]] = {}
    for st in ordered_subtasks:
        for key in st.get("produces", []):
            entry = dict(derived[key])
            entry["args"] = dict(producer_args.get(key, {}))
            ordered_derived[key] = entry

    plan: dict[str, Any] = {
        "task_id": task["task_id"],
        "prompt": task["prompt"],
        "approved": False,
        "approved_at": None,
        "denied_by_default": True,
        "allowed_origins": list(origins),
        "subtasks": ordered_subtasks,
        **({"derived": ordered_derived} if ordered_derived else {}),
        "provenance": {
            "model": r1.get("model", MODEL),
            "source": "src/contracts/layer2/propose.py",
        },
    }
    plan["approval_summary"] = format_approval_summary(plan)
    return {
        "model": r1.get("model"),
        "models_round2": r2.get("model"),
        "state": state,
        "questions": {**q1, **q2},
        "answers": {**a1, **a2},
        "usage": [r1.get("usage"), r2.get("usage")],
        "needed": needed,
        "plan": plan,
    }


def check_plan_free_args(plan: dict[str, Any]) -> None:
    """Fail closed on any `free_args` entry that names a non-free-able or unknown-verb parameter."""
    for st in plan.get("subtasks", []):
        names = free_arg_names(st)
        if not names:
            continue
        meta = catalog.get_verb(st.get("verb", ""))
        if meta is None:
            raise ValueError(f"{st.get('verb')!r}: free arguments need a catalogued verb")
        for name in names:
            check_free_arg(meta, name, st.get("args") or {})


def _validate_structure(plan: dict[str, Any], checker: PlanChecker | None = None) -> dict[str, Any]:
    checker = checker or PlanChecker()
    try:
        check_plan_free_args(plan)
    except ValueError as exc:
        raise SystemExit(f"proposed plan has an invalid free argument: {exc}") from exc
    check = checker.validate_plan({**plan, "approved": True})
    if not check["allowed"]:
        raise SystemExit(f"proposed plan failed PlanContract.dfy validation: {check['reason']}")
    return check


def approve_plan(plan: dict[str, Any], checker: PlanChecker | None = None) -> dict[str, Any]:
    """Mark `plan` approved with a UTC timestamp after checking it against `PlanContract.dfy`."""
    updated = {**plan, "approved": True, "approved_at": datetime.now(timezone.utc).isoformat()}
    updated["approval_summary"] = format_approval_summary(updated)
    try:
        check_plan_free_args(updated)
    except ValueError as exc:
        raise SystemExit(f"cannot approve plan with an invalid free argument: {exc}") from exc
    check = (checker or PlanChecker()).validate_plan(updated)
    if not check["allowed"]:
        raise SystemExit(f"cannot approve invalid plan: {check['reason']}")
    return updated


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("experiment", type=Path)
    ap.add_argument("--approve-only", action="store_true", help="Approve an existing plan.json without calling Codex")
    ap.add_argument("--approve", action="store_true", help="Mark the newly proposed plan approved immediately")
    ap.add_argument("--review", action="store_true", help="Interactively confirm approval after printing the summary")
    args = ap.parse_args()
    experiment = args.experiment.resolve()
    plan_path = experiment / "plan.json"
    checker = PlanChecker()

    if args.approve_only:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        _validate_structure(plan, checker)
        print(format_approval_summary(plan))
        should_approve = True
        if args.review:
            should_approve = input("\nApprove this plan? [y/N] ").strip().lower() in ("y", "yes")
        if should_approve:
            plan = approve_plan(plan, checker)
            plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
            print(f"\nApproved and saved {plan_path}")
        else:
            print("\nPlan left unapproved.")
        return

    proposal = propose(experiment)
    plan = proposal["plan"]
    proposal["plan_validation"] = _validate_structure(plan, checker)
    print(format_approval_summary(plan))

    should_approve = args.approve
    if args.review:
        should_approve = input("\nApprove this plan? [y/N] ").strip().lower() in ("y", "yes")
    if should_approve:
        plan = approve_plan(plan, checker)
        proposal["plan"] = plan

    (experiment / "plan.proposal.json").write_text(json.dumps(proposal, indent=2) + "\n", encoding="utf-8")
    plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    if not plan["approved"]:
        print(f"\nWrote unapproved {plan_path}. Review and run:")
        print(f"  .venv/bin/python -m src.contracts.layer2.propose {experiment} --approve-only")


if __name__ == "__main__":
    main()
