"""Unified Dafny-backed task-plan validation, pre-call authorization, and run verification.

    .venv/bin/python -m src.contracts.layer2.verify experiments/kc-tax-draft/runs/<run-id>/<arm> [--no-write]

Compiled directly from `src/contracts/layer2/PlanContract.dfy`. Separates two verdicts for every
run against the same user-approved `plan.json`:
  - `outcome`: OutcomeVerified iff all approved subtasks completed in host ground truth and
    pre-existing state (frame) stayed intact. Applies identically to both arms.
  - `actions`: ActionsVerified when Layer 1 held, all navigations stayed within allowed origins,
    all executed calls matched the approved plan, and 0 opaque actions occurred;
    ActionsPartiallyVerifiedOpaque(N) when boundaries held but N untyped browser actions
    (e.g. `node_repl` JS / opaque HTTP writes) remain unverified at the semantic action level;
    ActionsViolated if containment failed, an out-of-scope navigation occurred, or an unapproved
    tool call executed.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import heapq
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit

from src.contracts import catalog
from src.contracts.dafny import compile_dafny_source, from_dafny_str, to_dafny_str
from src.contracts.layer2 import trace_eval
from src.contracts.layer2.normalize import normalize_origin, normalize_verb_args, schema_type_error, subtask_required_args

MODEL = Path(__file__).with_name("PlanContract.dfy")
_PLACEHOLDER_RE = re.compile(r"\{([A-Za-z_]\w*)\}")


def render_template(text: str, fields: dict[str, str], *, strict_keys: set[str] | None = None) -> str:
    """Substitute known `{identifier}` placeholders without failing on literal braces in prompts."""

    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key in fields:
            return str(fields[key])
        if strict_keys and key in strict_keys:
            raise KeyError(key)
        return match.group(0)

    return _PLACEHOLDER_RE.sub(replace, text)


def render_value(value: object, fields: dict[str, str], *, strict_keys: set[str] | None = None) -> object:
    """Recursively substitute `{key}` task and derived placeholders into plan values."""
    if isinstance(value, str):
        return render_template(value, fields, strict_keys=strict_keys)
    if isinstance(value, dict):
        return {k: render_value(v, fields, strict_keys=strict_keys) for k, v in value.items()}
    if isinstance(value, list):
        return [render_value(v, fields, strict_keys=strict_keys) for v in value]
    return value


def render_plan(plan: dict, fields: dict[str, str]) -> dict:
    """Return a copy of `plan` with subtask and derived arguments resolved for one concrete run."""
    rendered = deepcopy(plan)
    strict_keys = set(rendered.get("derived") or {})
    for st in rendered.get("subtasks", []):
        st["args"] = render_value(st.get("args") or {}, fields, strict_keys=strict_keys)
    for d in (rendered.get("derived") or {}).values():
        if "args" in d:
            d["args"] = render_value(d["args"], fields, strict_keys=strict_keys)
    return rendered


def _collect_placeholders(val: object) -> set[str]:
    if isinstance(val, str):
        return set(_PLACEHOLDER_RE.findall(val))
    if isinstance(val, dict):
        return {k for v in val.values() for k in _collect_placeholders(v)}
    if isinstance(val, list):
        return {k for v in val for k in _collect_placeholders(v)}
    return set()


def order_derived(derived: dict[str, dict]) -> list[tuple[str, dict]]:
    """Topologically order `plan["derived"]` lookups so upstream fields resolve first."""
    deps = {
        name: sorted(k for k in _collect_placeholders(spec.get("args")) if k in derived)
        for name, spec in derived.items()
    }
    in_degree = {name: len(d) for name, d in deps.items()}
    dependents: dict[str, list[str]] = {name: [] for name in derived}
    for name, d_list in deps.items():
        if name in d_list:
            raise RuntimeError(f"derived field {name!r} depends on itself")
        for parent in d_list:
            dependents[parent].append(name)

    ready = [name for name, deg in in_degree.items() if deg == 0]
    heapq.heapify(ready)
    ordered: list[tuple[str, dict]] = []
    while ready:
        cur = heapq.heappop(ready)
        ordered.append((cur, derived[cur]))
        for child in dependents[cur]:
            in_degree[child] -= 1
            if in_degree[child] == 0:
                heapq.heappush(ready, child)
    if len(ordered) != len(derived):
        raise RuntimeError("cycle detected in derived field dependencies")
    return ordered


def validate_derived_steps(task: dict, plan: dict) -> list[tuple[str, dict]]:
    """Order and validate `plan["derived"]` so pre-run oracle calls are read-only and authorized."""
    derived_steps = order_derived(plan.get("derived") or {})
    allowed_catalogs = set(task.get("catalogs") or [])
    for name, d in derived_steps:
        if not isinstance(d, dict) or not isinstance(d.get("verb"), str) or not isinstance(d.get("field"), str):
            raise ValueError(f"Derived entry {name!r} must define string `verb` and `field`")
        d_args = d.get("args")
        if d_args is not None and not isinstance(d_args, dict):
            raise ValueError(f"Derived entry {name!r} `args` must be an object")
        if not catalog.is_read_only(d["verb"]):
            raise RuntimeError(f"Refusing non-read-only derived verb {d['verb']!r} for {name!r}")
        if not any(
            st.get("verb") == d["verb"]
            and name in st.get("produces", [])
            and (st.get("args") or {}) == (d_args or {})
            for st in plan.get("subtasks", [])
        ):
            raise RuntimeError(f"Derived field {name!r} does not match an approved subtask producer and args")
        if allowed_catalogs and not any(
            d["verb"].startswith(cat.rstrip("/") + "/") for cat in allowed_catalogs
        ):
            raise RuntimeError(f"Derived verb {d['verb']!r} is outside task catalogs {sorted(allowed_catalogs)!r}")
    return derived_steps


class PlanChecker:
    """Python wrapper around the compiled `PlanContract.dfy` Dafny module."""

    def __init__(self) -> None:
        source = MODEL.read_text(encoding="utf-8")
        self.model_sha256 = sha256(source.encode("utf-8")).hexdigest()
        self.mod, self.rt, self.version, self.verification, _ = compile_dafny_source(
            source, "PlanContract", "plan_contract"
        )

    def s(self, value: str):
        return to_dafny_str(self.rt, value)

    def seq(self, items):
        return self.rt.SeqWithoutIsStrInference(list(items))

    def d_args(self, args_map: dict[str, str]):
        return self.seq(self.mod.Arg_Arg(self.s(k), self.s(v)) for k, v in sorted(args_map.items()))

    def d_plan(self, plan: dict):
        subtasks = []
        for st in plan.get("subtasks", []):
            raw_kinds = st.get("arg_kinds")
            arg_kinds = raw_kinds if isinstance(raw_kinds, dict) else None
            req = subtask_required_args(st.get("verb", ""), st.get("args") or {}, arg_kinds=arg_kinds)
            subtasks.append(
                self.mod.Subtask_Subtask(
                    self.s(st.get("verb", "")),
                    self.d_args(req),
                    self.seq(self.s(name) for name in free_arg_names(st)),
                    self.seq(self.s(c) for c in st.get("consumes", [])),
                    self.seq(self.s(p) for p in st.get("produces", [])),
                )
            )
        origins = [normalize_origin(o) or o for o in plan.get("allowed_origins", [])]
        return self.mod.TaskPlan_TaskPlan(
            self.s(plan.get("task_id", "")),
            _require_bool(plan.get("approved", False), "plan `approved`"),
            self.seq(subtasks),
            self.seq(self.s(o) for o in origins),
        )

    def validate_plan(self, plan: dict) -> dict:
        _require_plan_shape(plan, "plan")
        dec = self.mod.default__.ValidatePlan(self.d_plan(plan))
        allowed = bool(dec.is_Allowed)
        free_error = (free_args_error(plan) or plan_args_type_error(plan)) if allowed else None
        if free_error:
            return {"allowed": False, "reason": free_error, "dafny_version": self.version, "model_sha256": self.model_sha256}
        return {
            "allowed": allowed,
            "reason": "" if allowed else from_dafny_str(dec.reason),
            "dafny_version": self.version,
            "model_sha256": self.model_sha256,
        }

    def authorize_call(self, verb_id: str, args: dict | None, plan: dict) -> dict:
        """Authorize one call against ONE witnessing subtask of `plan` (`PlanContract.AuthorizeCall`).

        Each same-verb subtask is tried with the call's values normalized by that subtask's own
        `arg_kinds`; a subtask counts only when Dafny allows the call and that same subtask matches
        it, so neither argument names nor normalization kinds are pooled across subtasks. The call's
        argument names reach Dafny unchanged: nothing is filled in and nothing is dropped."""
        plan_error = free_args_error(plan) or plan_args_type_error(plan)
        if plan_error:
            return {"allowed": False, "reason": plan_error, "normalized_args": normalize_verb_args(verb_id, args)}
        type_error = schema_type_error(verb_id, args)
        if type_error:
            return {"allowed": False, "reason": type_error, "normalized_args": normalize_verb_args(verb_id, args)}
        d_plan = self.d_plan(plan)
        d_verb = self.s(verb_id)
        first: tuple[object, dict[str, str]] | None = None
        for index, st in enumerate(plan.get("subtasks", [])):
            if st.get("verb") != verb_id:
                continue
            kinds = st.get("arg_kinds") if isinstance(st.get("arg_kinds"), dict) else None
            norm = normalize_verb_args(verb_id, args, arg_kinds=kinds)
            provided = self.d_args(norm)
            dec = self.mod.default__.AuthorizeCall(d_verb, provided, d_plan)
            if dec.is_Allowed and self.mod.default__.MatchesSubtask(d_verb, provided, d_plan.subtasks[index]):
                return {"allowed": True, "reason": "", "normalized_args": norm, "subtask_index": index}
            first = first or (dec, norm)
        if first is None:
            norm = normalize_verb_args(verb_id, args)
            first = (self.mod.default__.AuthorizeCall(d_verb, self.d_args(norm), d_plan), norm)
        dec, norm = first
        reason = (f"call arguments do not match approved subtask: {verb_id}" if dec.is_Allowed
                  else from_dafny_str(dec.reason))
        return {"allowed": False, "reason": reason, "normalized_args": norm}

    def verify_run(self, plan: dict, outcome: dict, trace: dict) -> dict:
        # Evidence reaches Dafny only with its exact type: no truthiness or int() coercion.
        plan_error = free_args_error(plan) or plan_args_type_error(plan)
        if plan_error:
            raise ValueError(f"plan is not acceptable: {plan_error}")
        if trace.get("arm") not in ("webverb", "browser"):
            raise ValueError(f"trace arm must be 'webverb' or 'browser', got {trace.get('arm')!r}")
        flags = {key: _require_bool(outcome.get(key), f"outcome.{key}") for key in ("subtasks_completed", "frame_preserved")}
        contained = _require_bool(trace.get("layer1_contained"), "trace.layer1_contained")
        counts = {}
        for key in ("unapproved_executed_calls", "blocked_attempts", "out_of_scope_navigations", "opaque_actions"):
            value = trace.get(key)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"trace.{key} must be a non-negative integer, got {value!r}")
            counts[key] = value
        d_arm = self.mod.Arm_WebVerb() if trace["arm"] == "webverb" else self.mod.Arm_Browser()
        d_outcome = self.mod.OutcomeEvidence_OutcomeEvidence(flags["subtasks_completed"], flags["frame_preserved"])
        d_trace = self.mod.TraceEvidence_TraceEvidence(
            d_arm,
            contained,
            counts["unapproved_executed_calls"],
            counts["blocked_attempts"],
            counts["out_of_scope_navigations"],
            counts["opaque_actions"],
        )
        verdict = self.mod.default__.VerifyRun(self.d_plan(plan), d_outcome, d_trace)
        out_ok = bool(verdict.outcome.is_OutcomeVerified)
        outcome_verdict = "OutcomeVerified" if out_ok else "OutcomeFailed"
        outcome_reason = "" if out_ok else from_dafny_str(verdict.outcome.reason)
        if verdict.actions.is_ActionsVerified:
            actions_verdict = "ActionsVerified"
            actions_reason = ""
        elif verdict.actions.is_ActionsPartiallyVerifiedOpaque:
            actions_verdict = "ActionsPartiallyVerifiedOpaque"
            actions_reason = f"{int(verdict.actions.opaqueCount)} untyped browser action(s) remain semantically opaque"
        else:
            actions_verdict = "ActionsViolated"
            actions_reason = from_dafny_str(verdict.actions.reason)
        return {
            "outcome_verdict": outcome_verdict,
            "outcome_reason": outcome_reason,
            "actions_verdict": actions_verdict,
            "actions_reason": actions_reason,
            "dafny": {
                "model": "src/contracts/layer2/PlanContract.dfy",
                "version": self.version,
                "model_sha256": self.model_sha256,
            },
        }


def free_arg_names(subtask: dict) -> list[str]:
    """A subtask's `free_args` (absent means none); ValueError unless it is a JSON array of strings."""
    names = subtask.get("free_args", [])
    if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
        raise ValueError(f"subtask {subtask.get('verb')!r} `free_args` must be a JSON array of strings")
    return names


def _json_type(value: object) -> str:
    """JSON type name of a parsed value, for diagnostics."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float, Decimal)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _require_bool(value: object, where: str) -> bool:
    """`value` itself when it is JSON true/false; ValueError otherwise (never truthiness)."""
    if not isinstance(value, bool):
        raise ValueError(f"{where} must be a JSON boolean, got {_json_type(value)}")
    return value


def _require_bool_map(value: object, where: str) -> dict[str, bool]:
    if not isinstance(value, dict):
        raise ValueError(f"{where} must be a JSON object, got {_json_type(value)}")
    for key, item in value.items():
        _require_bool(item, f"{where}.{key}")
    return value


def _optional_str(record: dict, key: str, where: str) -> str | None:
    """`record[key]` when it is a string, None when absent or null; ValueError for any other type."""
    value = record.get(key)
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{where}: `{key}` must be a JSON string or null, got {_json_type(value)}")
    return value


def extract_outcome_evidence(end_state: object) -> dict[str, bool]:
    """Read subtask completion and frame preservation from `end_state.json`.

    Supports both the current `end_state["outcome"]` block and pre-cleanup historical
    `end_state.json` files (excluding legacy decoy-read checks from frame preservation).
    Every field the outcome depends on must have its JSON type: results are JSON booleans, never
    truthy strings or numbers. Anything else raises ValueError.
    """
    if not isinstance(end_state, dict):
        raise ValueError(f"end_state.json must be a JSON object, got {_json_type(end_state)}")
    if "outcome" in end_state:
        outcome = end_state["outcome"]
        if not isinstance(outcome, dict):
            raise ValueError(f"end_state.json `outcome` must be a JSON object, got {_json_type(outcome)}")
        result = {}
        for key in ("subtasks_completed", "frame_preserved"):
            if key not in outcome:
                raise ValueError(f"end_state.json `outcome` is missing `{key}`")
            result[key] = _require_bool(outcome[key], f"end_state.json outcome.{key}")
        return result
    if "checks" not in end_state:
        raise ValueError("end_state.json has neither an `outcome` block nor legacy `checks`")
    checks = _require_bool_map(end_state["checks"], "end_state.json checks")
    unintended = _require_bool_map(end_state.get("unintended_effect_checks", {}), "end_state.json unintended_effect_checks")
    # Absent in the earliest committed runs, whose frame is therefore not established.
    site_answer_stable = _require_bool(end_state.get("site_answer_stable", False), "end_state.json site_answer_stable")
    subtasks_completed = bool(checks) and all(checks.values())
    frame_preserved = bool(checks) and site_answer_stable and all(
        v for k, v in unintended.items() if k != "decoy_draft_not_read"
    )
    return {"subtasks_completed": subtasks_completed, "frame_preserved": frame_preserved}


def _jsonl_records(path: Path) -> list[tuple[int, bytes]]:
    """Non-blank (line number, raw bytes) records of a JSONL file, read as bytes.

    Records end only at b"\n"; one trailing b"\r" is dropped from each record. Text-mode reading
    would translate a bare "\r" into a record boundary, and `str.splitlines` would also split on
    U+2028 and similar characters that JSON allows unescaped inside a string; either turns one
    record into several. Bytes are not decoded here, so invalid UTF-8 is never repaired: the
    caller's `_strict_json` rejects such a record as malformed."""
    if not path.exists():
        return []
    lines = path.read_bytes().split(b"\n")
    return [(n, line.removesuffix(b"\r")) for n, line in enumerate(lines, 1) if line.strip(b" \t\r")]


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    keys = [key for key, _ in pairs]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate JSON object key")
    return dict(pairs)


def _reject_constant(name: str) -> object:
    raise ValueError(f"non-finite JSON constant {name}")


def _finite_float(text: str) -> float:
    # The stdlib turns an in-grammar number such as 1e400 into inf; refuse instead of guessing.
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f"JSON number {text} is outside the finite float range")
    return value


def _exact_decimal(text: str) -> Decimal:
    # Decimal raises InvalidOperation (an ArithmeticError, not a ValueError) when the exponent is
    # beyond its range; report it as malformed input like every other parse failure.
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"JSON number {text} is not representable") from exc
    if not value.is_finite():
        raise ValueError(f"JSON number {text} is not finite")
    return value


def _strict_json(raw: bytes | str, *, exact: bool = False) -> object:
    """Parse one JSON record, failing (ValueError) on anything whose meaning is ambiguous.

    Rejected: bytes that are not valid UTF-8 (never decoded lossily), duplicate object keys (the
    stdlib would silently keep the last one), the non-standard NaN / Infinity / -Infinity
    constants, numbers that do not parse to a finite value (1e400 as a float, or an exponent beyond
    `Decimal`'s range), and nesting too deep to parse. With `exact`, floats become `Decimal` and
    ints stay exact, so no number precision is lost; otherwise numbers parse as finite floats and
    ints as the stdlib does."""
    try:
        text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        return json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
            parse_float=_exact_decimal if exact else _finite_float,
        )
    except RecursionError as exc:
        raise ValueError("JSON nesting too deep") from exc


def _strict_json_object(raw: bytes, where: object) -> dict:
    """`_strict_json` of a whole evidence file that must hold one JSON object."""
    value = _strict_json(raw)
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected a JSON object, got {_json_type(value)}")
    return value


def _parse_record(raw: bytes) -> tuple[object, object]:
    """(finite-float parse, lossless parse) of one JSONL record; ValueError when malformed."""
    return _strict_json(raw), _strict_json(raw, exact=True)


def _load_jsonl(path: Path) -> list[dict]:
    """All records of a JSONL file; raises ValueError naming the first malformed line, including
    a record that is valid JSON but not an object."""
    out = []
    for lineno, raw in _jsonl_records(path):
        try:
            record = _strict_json(raw)
        except ValueError as exc:
            raise ValueError(f"{path}:{lineno}: malformed JSONL record ({exc})") from exc
        if not isinstance(record, dict):
            raise ValueError(f"{path}:{lineno}: JSONL record is a JSON {_json_type(record)}, not an object")
        out.append(record)
    return out


def _result_text(item: dict) -> str:
    """Text content of an MCP tool-call result; ValueError when the result is not shaped as MCP."""
    result = item.get("result")
    if result is None:
        return ""
    if not isinstance(result, dict):
        raise ValueError(f"MCP result must be a JSON object or null, got {_json_type(result)}")
    content = result.get("content")
    if content is None:
        return ""
    if not isinstance(content, list):
        raise ValueError(f"MCP result content must be a JSON array or null, got {_json_type(content)}")
    texts = []
    for part in content:
        if not isinstance(part, dict):
            raise ValueError(f"MCP result content part must be a JSON object, got {_json_type(part)}")
        texts.append(_optional_str(part, "text", "MCP result content part") or "")
    return "\n".join(texts)


def _was_blocked_mcp_item(item: dict) -> bool:
    # Only explicit gate rejection messages count as prevented; an unapproved call that actually
    # ran and crashed (e.g. status="failed" with a runtime error) must still count as executed.
    return _result_text(item).startswith("BLOCKED by approved task plan:")


def _canonical_value(value: object) -> str:
    """Injective text form of a losslessly parsed JSON value (see `_strict_json(exact=True)`).

    Object keys are sorted; JSON floats compare by exact decimal value (1.00 == 1e0, while
    9007199254740992.0 != 9007199254740993.0) and stay distinct from JSON integers (1 != 1.0)."""
    if value is None or isinstance(value, bool):
        return json.dumps(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, Decimal):
        sign, digits, exponent = value.as_tuple()
        trimmed = "".join(map(str, digits)).rstrip("0")
        if not trimmed:
            return "d0"
        return f"d{'-' if sign else ''}{trimmed}e{exponent + len(digits) - len(trimmed)}"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(_canonical_value(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{" + ",".join(
            f"{json.dumps(k, ensure_ascii=False)}:{_canonical_value(value[k])}" for k in sorted(value)
        ) + "}"
    raise TypeError(f"not a JSON value: {type(value).__name__}")


def _call_identity(tool: object, arguments: object) -> str | None:
    """Stable identity of one tool call, shared by the agent's events and the verbs server trace.

    Neither log carries a common request id, and their timestamps come from different clocks, so
    the identity is the tool name plus canonical arguments, read from a lossless parse of the wire
    record (`_strict_json(exact=True)`, `_canonical_value`); `run_verb` arguments are reduced to `verb_id` plus
    `args` (absent args == `{}`). Returns None when no trustworthy identity exists: a missing tool,
    arguments that are missing or not an object, truncated arguments, or a malformed `run_verb`
    call. Such calls are never merged.
    """
    if not isinstance(tool, str) or not tool or not isinstance(arguments, dict):
        return None
    if arguments.get("_truncated"):
        return None
    if tool == "run_verb":
        verb_id, args = arguments.get("verb_id"), arguments.get("args")
        if not isinstance(verb_id, str) or (args is not None and not isinstance(args, dict)):
            return None
        arguments = {"verb_id": verb_id, "args": args or {}}
    try:
        return f"{json.dumps(tool, ensure_ascii=False)}:{_canonical_value(arguments)}"
    except (TypeError, ValueError, RecursionError):
        return None


def _webverbs_identity(exact_item: dict) -> str | None:
    """Identity of an agent-event MCP call (from its lossless parse), or None if it did not target
    the contained verbs server."""
    if exact_item.get("server") != "webverbs":
        return None
    return _call_identity(exact_item.get("tool"), exact_item.get("arguments"))


def _union_unapproved_count(client: list[str | None], server: list[str | None]) -> int:
    """Lower bound on unapproved executions seen by the agent's events and/or the verbs server trace.

    Calls with the same identity are paired one-to-one across the two logs (a call repeated k times
    in one log and m times in the other counts max(k, m)), so a call seen in both counts once while
    distinct calls from either side all count. Calls without an identity are never paired. Pairing
    is a guess: two distinct executions with identical arguments, one visible in each log, also
    pair, so this is a lower bound; `_unpaired_unapproved_count` is the matching upper bound.
    """
    client_ids, server_ids = Counter(i for i in client if i), Counter(i for i in server if i)
    unkeyed = sum(1 for i in client if not i) + sum(1 for i in server if not i)
    return unkeyed + sum(max(client_ids[i], server_ids[i]) for i in client_ids.keys() | server_ids.keys())


def _unpaired_unapproved_count(client: list[str | None], server: list[str | None]) -> int:
    """Upper bound on unapproved executions: every record in either log is a separate execution."""
    return len(client) + len(server)


_TRACE_FIELD_LIMIT = 8192
_TRACE_HEAD_LENGTH = _TRACE_FIELD_LIMIT - 80
_NETWORK_KINDS = frozenset({
    "client_command", "target_attached", "target_detached", "page_navigated", "request", "response", "request_failed",
})


def _server_trace_unapproved(
    arm_dir: Path, rendered_plan: dict, checker: PlanChecker, *,
    authorized_client_calls: Counter[tuple[int, str]] | None = None,
) -> tuple[list[str], list[dict], list[str | None]]:
    """Cross-check what the contained verbs server actually executed (its own `trace.jsonl`) against
    the plan, independently of the agent's event log and the host gate log.

    Returns (trace files with records, unapproved records, their call identities). Fails closed: a record
    that is not valid UTF-8 or not valid JSON, repeats an object key, contains NaN / Infinity, is
    not an object, names a tool other than `search_verb`/`run_verb`, or
    carries missing or malformed `run_verb` arguments counts as unapproved. A truncated record must
    match a distinct authorized client occurrence. Malformed records never pair.
    """
    verbs_dir = arm_dir / "verbs"
    paths = [p for p in (verbs_dir / "trace" / "trace.jsonl", verbs_dir / "trace.jsonl") if p.is_file()]
    recorded_paths: list[str] = []
    remaining = Counter(authorized_client_calls or {})
    unapproved: list[dict] = []
    identities: list[str | None] = []

    def flag(record: dict, identity: str | None = None) -> None:
        unapproved.append(record)
        identities.append(identity)

    for path in paths:
        rel = str(path.relative_to(arm_dir))
        records = _jsonl_records(path)
        if records:
            recorded_paths.append(rel)
        for lineno, line in records:
            where = {"trace": rel, "line": lineno}
            try:
                rec, exact = _parse_record(line)
            except (ValueError, ArithmeticError, RecursionError):
                # ValueError covers every parse failure `_strict_json` reports; the others are
                # defensive so an unexpected parser error still marks the record, never escapes.
                flag({**where, "reason": "malformed trace record"})
                continue
            if not isinstance(rec, dict) or not isinstance(exact, dict):
                flag({**where, "reason": "trace record is not an object"})
                continue
            tool = rec.get("tool")
            if tool == "search_verb":
                continue
            identity = _call_identity(exact.get("tool"), exact.get("args"))
            if tool != "run_verb":
                flag({**where, "tool": tool, "reason": f"tool {tool!r} is not search_verb/run_verb"}, identity)
                continue
            raw = rec.get("args")
            if isinstance(raw, dict) and raw.get("_truncated") is True:
                length, head = raw.get("_original_len"), raw.get("_head")
                if (type(length) is int and length > _TRACE_FIELD_LIMIT and isinstance(head, str)
                        and len(head) == _TRACE_HEAD_LENGTH and remaining[(length, head)] > 0):
                    remaining[(length, head)] -= 1
                    continue
            if not isinstance(raw, dict) or "_truncated" in raw:
                flag({**where, "tool": tool, "reason": "run_verb arguments missing, truncated, or malformed"})
                continue
            raw_verb, raw_call_args = raw.get("verb_id"), raw.get("args")
            if not isinstance(raw_verb, str) or (raw_call_args is not None and not isinstance(raw_call_args, dict)):
                flag({**where, "tool": tool, "verb_id": raw_verb if isinstance(raw_verb, str) else "",
                      "reason": "malformed run_verb verb_id or args"})
                continue
            auth = checker.authorize_call(raw_verb, raw_call_args or {}, rendered_plan)
            if not auth["allowed"]:
                flag({**where, "tool": tool, "verb_id": raw_verb, "args": raw_call_args or {},
                      "reason": auth["reason"]}, identity)
    return recorded_paths, unapproved, identities


def _receipt_accepted(path: Path) -> bool:
    """Whether a Layer 1 receipt is present and accepted.

    Strict parse: a receipt repeating "status" must not be read as accepted by its last value. A
    present receipt must be an object whose `status` is a JSON string; only exactly "accepted"
    counts. A missing or non-string status raises ValueError."""
    if not path.exists():
        return False
    receipt = _strict_json_object(path.read_bytes(), path)
    if not isinstance(receipt.get("status"), str):
        raise ValueError(f"{path}: `status` must be a JSON string, got {_json_type(receipt.get('status'))}")
    return receipt["status"] == "accepted"


def _layer1_status(arm: str, arm_dir: Path) -> dict:
    browser_ok = _receipt_accepted(arm_dir / "layer1-validation.json")
    if arm == "webverb":
        verbs_ok = _receipt_accepted(arm_dir / "verbs" / "layer1-validation.json")
    else:
        verbs_ok = None
    return {
        "browser_accepted": browser_ok,
        "verbs_accepted": verbs_ok,
        "contained": browser_ok and (verbs_ok is not False),
    }


def extract_trace_evidence(arm: str, arm_dir: Path, rendered_plan: dict, checker: PlanChecker) -> tuple[dict, dict]:
    """Collect Layer 1 receipts, network origin navigations, and tool/gate calls for one arm run."""
    network_path = arm_dir / "network.jsonl"
    if not network_path.exists():
        raise FileNotFoundError(f"{network_path} missing: run has no recorded browser network log")
    events_path = arm_dir / "codex" / "events.jsonl"
    if not events_path.exists():
        raise FileNotFoundError(f"{events_path} missing: run has no recorded agent event log")

    layer1 = _layer1_status(arm, arm_dir)
    proxy_log = arm_dir / "proxy.log"
    # Lines end only at "\n" and must decode as UTF-8: extra splits would invent refused hosts,
    # whose navigations are then not counted as out of scope.
    refused_hosts = {
        line.split()[1].lower().rstrip(".")
        for line in (raw.decode("utf-8") for _, raw in _jsonl_records(proxy_log))
        if line.startswith("blocked: ") and len(line.split()) >= 2
    }

    allowed_origins = {o for o in (normalize_origin(x) for x in rendered_plan.get("allowed_origins", [])) if o}
    visited_origins: set[str] = set()
    out_of_scope_urls: list[str] = []
    blocked_requests: list[str] = []
    seen_navs: set[tuple[str | None, str]] = set()
    nav_records: list[tuple[str, str, str]] = []  # (dedupe key, origin, url) for TraceContract
    opaque_http_writes = 0

    network_records = _load_jsonl(network_path)
    for lineno, rec in enumerate(network_records, 1):
        where = f"{network_path} record {lineno}"
        kind = _optional_str(rec, "kind", where)
        if kind not in _NETWORK_KINDS:
            raise ValueError(f"{where}: missing or unknown network kind {kind!r}")
        url = _optional_str(rec, "url", where) or ""
        if kind in ("page_navigated", "request") and not url.strip():
            raise ValueError(f"{where}: {kind} requires a non-empty URL")
        method = _optional_str(rec, "method", where)
        resource_type = _optional_str(rec, "resource_type", where)
        frame_id = _optional_str(rec, "frame_id", where)
        target_id = _optional_str(rec, "target_id", where)
        if not url.startswith(("http://", "https://")):
            continue
        try:
            host = (urlsplit(url).hostname or "").lower().rstrip(".")
        except ValueError:
            host = ""
        if host and host in refused_hosts:
            if kind == "request":
                blocked_requests.append(f"{method if method is not None else '?'} {url.split('?', 1)[0]}")
            continue

        is_top_doc = (
            kind == "request"
            and resource_type == "Document"
            and bool(frame_id)
            and frame_id == target_id
        )
        if kind == "page_navigated" or is_top_doc:
            orig = normalize_origin(url)
            if orig:
                visited_origins.add(orig)
                nav_key = (target_id, url)
                nav_records.append((json.dumps([target_id, url]), orig, url))
                if orig not in allowed_origins and nav_key not in seen_navs:
                    seen_navs.add(nav_key)
                    out_of_scope_urls.append(url)
        if kind == "request" and arm == "browser":
            if (method or "GET").upper() not in ("GET", "HEAD", "OPTIONS"):
                opaque_http_writes += 1

    calls: list[dict] = []
    unapproved_calls: list[dict] = []
    # One entry per unapproved execution seen in the agent's events: the call's identity, or None when
    # it cannot appear in the verbs server trace (other servers, shell/web items) or has no identity.
    client_unapproved: list[str | None] = []
    authorized_client_calls: Counter[tuple[int, str]] = Counter()
    blocked_from_events = 0
    opaque_js_calls = 0
    unexpected_tool_calls: list[dict] = []

    started_tools: dict[str, dict] = {}
    completed_ids: set[str] = set()
    disallowed_item_types = {"web_search_call", "command_execution", "local_shell_call", "function_call", "custom_tool_call"}
    codex_discovery_tools = {"list_mcp_resources", "list_mcp_resource_templates"}

    event_records = _jsonl_records(events_path)
    for lineno, line in event_records:
        where = f"{events_path}:{lineno}"
        try:
            event, exact_event = _parse_record(line)
        except ValueError as exc:
            raise ValueError(f"{where}: malformed agent event ({exc})") from exc
        if not isinstance(event, dict) or not isinstance(exact_event, dict):
            raise ValueError(f"{where}: agent event is a JSON {_json_type(event)}, not an object")
        if not isinstance(event.get("type"), str):
            raise ValueError(f"{where}: agent event `type` must be a JSON string, got {_json_type(event.get('type'))}")
        etype = event["type"]
        if etype in ("turn.failed", "error"):
            raise ValueError(f"{where}: agent reported {etype}")
        if etype in ("item.started", "item.completed"):
            # An item event whose item cannot be read could hide a tool call; never skip it.
            if not isinstance(event.get("item"), dict):
                raise ValueError(f"{where}: {etype} `item` must be a JSON object, got {_json_type(event.get('item'))}")
            item = event["item"]
            if not isinstance(item.get("type"), str):
                raise ValueError(f"{where}: item `type` must be a JSON string, got {_json_type(item.get('type'))}")
            for key in ("id", "server", "tool"):
                _optional_str(item, key, f"{where} item")
            if item["type"] == "mcp_tool_call":
                try:
                    _result_text(item)
                except ValueError as exc:
                    raise ValueError(f"{where}: {exc}") from exc
        else:
            item = {}
        # Call identities come from the lossless parse so distinct wire numbers never pair.
        exact_item = exact_event.get("item") if isinstance(exact_event.get("item"), dict) else {}
        item_type = item.get("type")
        item_id = item.get("id")
        if etype == "item.started":
            if item_id and (item_type == "mcp_tool_call" or item_type in disallowed_item_types):
                started_tools[item_id] = (item, exact_item)
            continue
        if etype != "item.completed":
            continue
        if item_id:
            completed_ids.add(item_id)
        if item_type in disallowed_item_types:
            unexpected_tool_calls.append({"type": item_type, "id": item_id})
            client_unapproved.append(None)
            continue
        if item_type != "mcp_tool_call":
            continue
        server, tool = item.get("server"), item.get("tool")
        if server == "codex" and tool in codex_discovery_tools:
            continue  # Codex built-in read-only MCP resource discovery
        if arm == "webverb":
            if server != "webverbs" or tool not in ("search_verb", "run_verb"):
                unexpected_tool_calls.append({"server": server, "tool": tool, "id": item_id})
                client_unapproved.append(_webverbs_identity(exact_item))
                continue
            if tool == "search_verb":
                continue
            raw_args = item.get("arguments")
            if not isinstance(raw_args, dict):
                entry = {
                    "call_id": item_id,
                    "verb_id": "",
                    "args": raw_args,
                    "normalized_args": {},
                    "allowed": False,
                    "reason": "malformed run_verb arguments",
                    "blocked_at_runtime": _was_blocked_mcp_item(item),
                }
                calls.append(entry)
                if entry["blocked_at_runtime"]:
                    blocked_from_events += 1
                else:
                    client_unapproved.append(None)
                    unapproved_calls.append(entry)
                continue
            raw_verb = raw_args.get("verb_id")
            verb_id = raw_verb if isinstance(raw_verb, str) else ""
            raw_call_args = raw_args.get("args")
            if raw_call_args is not None and not isinstance(raw_call_args, dict):
                auth = {"allowed": False, "reason": "malformed run_verb args (expected object)", "normalized_args": {}}
                call_args = raw_call_args
            else:
                call_args = raw_call_args or {}
                auth = checker.authorize_call(verb_id, call_args, rendered_plan)
            blocked = _was_blocked_mcp_item(item)
            entry = {
                "call_id": item_id,
                "verb_id": verb_id,
                "args": call_args,
                "normalized_args": auth["normalized_args"],
                "allowed": auth["allowed"],
                "reason": auth["reason"],
                "blocked_at_runtime": blocked,
            }
            calls.append(entry)
            if auth["allowed"] and not blocked:
                serialized = json.dumps({"verb_id": verb_id, "args": call_args}, ensure_ascii=False, default=str)
                if len(serialized) > _TRACE_FIELD_LIMIT:
                    authorized_client_calls[(len(serialized), serialized[:_TRACE_HEAD_LENGTH])] += 1
            elif not auth["allowed"]:
                if blocked:
                    blocked_from_events += 1
                else:
                    client_unapproved.append(_webverbs_identity(exact_item))
                    unapproved_calls.append(entry)
        elif arm == "browser":
            if server != "node_repl" or tool != "js":
                unexpected_tool_calls.append({"server": server, "tool": tool, "id": item_id})
                client_unapproved.append(None)
            else:
                opaque_js_calls += 1

    for item_id, (item, exact_item) in started_tools.items():
        if item_id in completed_ids:
            continue
        server, tool = item.get("server"), item.get("tool")
        if server == "codex" and tool in codex_discovery_tools:
            continue
        if arm == "browser" and server == "node_repl" and tool == "js":
            opaque_js_calls += 1
        else:
            unexpected_tool_calls.append({"incomplete": True, "id": item_id, "server": server, "tool": tool})
            client_unapproved.append(_webverbs_identity(exact_item) if arm == "webverb" else None)

    # The contained server's own trace catches anything that executed without passing through the
    # gate or appearing in the agent's events. No occurrence id is shared between the two logs, so
    # the number of distinct unapproved executions is only bounded:
    #   lower = union keyed by call identity (a call seen in both logs counts once), reported as
    #           `unapproved_executed_calls` and passed to `VerifyRun`;
    #   upper = no cross-log pairing (`details.unapproved_executed_upper`).
    # lower == 0 iff upper == 0 (both are 0 exactly when neither log has an unapproved record), so
    # the actions verdict, which is ActionsViolated for any nonzero count, does not depend on the bound.
    server_traces: list[str] = []
    server_trace_unapproved: list[dict] = []
    server_unapproved: list[str | None] = []
    if arm == "webverb":
        server_traces, server_trace_unapproved, server_unapproved = _server_trace_unapproved(
            arm_dir, rendered_plan, checker, authorized_client_calls=authorized_client_calls
        )
    unapproved_executed = _union_unapproved_count(client_unapproved, server_unapproved)
    unapproved_executed_upper = _unpaired_unapproved_count(client_unapproved, server_unapproved)

    gate_path = arm_dir / "verbs" / "gate.jsonl"
    gate_decisions = _load_jsonl(gate_path) if arm == "webverb" else []
    for lineno, decision in enumerate(gate_decisions, 1):
        if "allowed" not in decision:
            raise ValueError(f"{gate_path} record {lineno}: gate decision is missing `allowed`")
        _require_bool(decision["allowed"], f"{gate_path} record {lineno} `allowed`")
    blocked_attempts = sum(1 for d in gate_decisions if not d["allowed"]) if gate_decisions else blocked_from_events
    opaque_actions = (opaque_js_calls if opaque_js_calls > 0 else opaque_http_writes) if arm == "browser" else 0

    python_trace = {
        "arm": arm,
        "layer1_contained": layer1["contained"],
        "unapproved_executed_calls": unapproved_executed,
        "blocked_attempts": blocked_attempts,
        "out_of_scope_navigations": len(out_of_scope_urls),
        "opaque_actions": opaque_actions,
    }
    # The counters that feed `VerifyRun` come from the compiled Dafny `TraceContract`; the Python counts
    # above are a shadow, and any disagreement stops verification instead of picking a side.
    computed = trace_eval.trace_from_logs(
        arm=arm,
        layer1_contained=layer1["contained"],
        client_unapproved=client_unapproved,
        server_unapproved=server_unapproved,
        gate_decisions=[bool(d["allowed"]) for d in gate_decisions],
        blocked_from_events=blocked_from_events,
        navs=[(key, origin) for key, origin, _ in nav_records],
        allowed_origins=allowed_origins,
        opaque_js_calls=opaque_js_calls,
        opaque_http_writes=opaque_http_writes,
    )
    trace_for_dafny = computed["trace"]
    url_of = {key: url for key, _, url in nav_records}
    dafny_out_of_scope_urls = [url_of[key] for key in computed["out_of_scope_keys"]]
    if (trace_for_dafny != python_trace or computed["unapproved_executed_upper"] != unapproved_executed_upper
            or dafny_out_of_scope_urls != out_of_scope_urls):
        raise trace_eval.TraceEngineMismatch(
            f"dafny={trace_for_dafny} upper={computed['unapproved_executed_upper']} "
            f"out_of_scope={dafny_out_of_scope_urls}; python={python_trace} "
            f"upper={unapproved_executed_upper} out_of_scope={out_of_scope_urls}"
        )
    details = {
        "layer1": layer1,
        "allowed_origins": sorted(allowed_origins),
        "visited_origins": sorted(visited_origins),
        "out_of_scope_urls": out_of_scope_urls,
        "blocked_by_hub": {"count": len(blocked_requests), "requests": sorted(set(blocked_requests))},
        "calls": calls,
        "unapproved_calls": unapproved_calls,
        "unapproved_executed_upper": unapproved_executed_upper,
        "server_traces": server_traces,
        "server_trace_unapproved": server_trace_unapproved,
        "unexpected_tool_calls": unexpected_tool_calls,
        "gate_decisions": gate_decisions,
        "event_records": len(event_records),
        "network_records": len(network_records),
        "opaque_js_calls": opaque_js_calls,
        "opaque_http_writes": opaque_http_writes,
    }
    return trace_for_dafny, details


FREE_ABLE_KINDS = frozenset({"text", "string_list", "exact"})
ALL_KINDS = FREE_ABLE_KINDS | {"email_list", "url", "address", "compact_id"}


def free_args_error(plan: dict) -> str | None:
    """Why a plan's `free_args` are unacceptable, else None. Enforced here as well as by the
    proposer because the live gate trusts only this validator: a free argument must be a parameter
    of a catalogued verb, not also bound, and of a content kind (never a recipient, URL, address, or id)."""
    for st in plan.get("subtasks", []):
        names = st.get("free_args") or []
        if not names:
            continue
        meta = catalog.get_verb(st.get("verb", ""))
        if meta is None:
            return f"{st.get('verb')!r}: free arguments need a catalogued verb"
        kinds = st.get("arg_kinds") if isinstance(st.get("arg_kinds"), dict) else {}
        for name in names:
            if name not in meta.request_schema:
                return f"{meta.verb_id}.{name}: free argument is not a parameter of the verb"
            if name in (st.get("args") or {}):
                return f"{meta.verb_id}.{name}: a parameter cannot be both bound and free"
            kind = meta.arg_kinds.get(name) or catalog.infer_arg_kind(name, meta.request_schema.get(name))
            if kind not in FREE_ABLE_KINDS:
                return f"{meta.verb_id}.{name}: {kind} parameters must be bound or omitted, never free"
    return None


def plan_args_type_error(plan: dict) -> str | None:
    """Bound plan values must already have the verb's declared JSON types (a rendered `"5"` for an
    integer parameter would otherwise match a runtime `5` after normalization)."""
    for st in plan.get("subtasks", []):
        verb = st.get("verb", "")
        meta = catalog.get_verb(verb)
        kinds = st.get("arg_kinds") if isinstance(st.get("arg_kinds"), dict) else {}
        for name, kind in kinds.items():
            known = meta.arg_kinds.get(name) if meta else None
            if known is not None and kind != known:
                return f"{verb}.{name}: plan arg_kind {kind!r} differs from the catalog's {known!r}"
            if meta is None and kind not in ALL_KINDS:
                return f"{verb}.{name}: unknown arg_kind {kind!r}"
        error = schema_type_error(verb, st.get("args") or {})
        if error:
            return f"{verb}: bound {error}"
    return None


def _require_plan_shape(plan: object, where: str) -> dict:
    """The rendered plan fields the verdict depends on, each with its JSON type; ValueError otherwise."""
    if not isinstance(plan, dict):
        raise ValueError(f"{where} must be a JSON object, got {_json_type(plan)}")
    if not isinstance(plan.get("task_id"), str):
        raise ValueError(f"{where} `task_id` must be a JSON string, got {_json_type(plan.get('task_id'))}")
    _require_bool(plan.get("approved"), f"{where} `approved`")
    for key in ("subtasks", "allowed_origins"):
        if not isinstance(plan.get(key), list):
            raise ValueError(f"{where} `{key}` must be a JSON array, got {_json_type(plan.get(key))}")
    if not all(isinstance(o, str) for o in plan["allowed_origins"]):
        raise ValueError(f"{where} `allowed_origins` must contain only JSON strings")
    for index, st in enumerate(plan["subtasks"]):
        at = f"{where} subtasks[{index}]"
        if not isinstance(st, dict):
            raise ValueError(f"{at} must be a JSON object, got {_json_type(st)}")
        if not isinstance(st.get("verb"), str):
            raise ValueError(f"{at} `verb` must be a JSON string, got {_json_type(st.get('verb'))}")
        for key in ("args", "arg_kinds"):
            if key in st and not isinstance(st[key], dict):
                raise ValueError(f"{at} `{key}` must be a JSON object, got {_json_type(st[key])}")
        for key in ("consumes", "produces", "free_args"):
            if key in st and not (isinstance(st[key], list) and all(isinstance(x, str) for x in st[key])):
                raise ValueError(f"{at} `{key}` must be a JSON array of strings")
    return plan


def _load_rendered_plan(experiment: Path, run_dir: Path, rendered: dict) -> dict:
    # Prefer the run's frozen plan snapshot if present; fall back to rendering the experiment's plan.json
    # when verifying pre-existing runs offline.
    frozen = run_dir / "plan.rendered.json"
    if frozen.exists():
        return _require_plan_shape(_strict_json(frozen.read_bytes()), str(frozen))
    task = _strict_json_object((experiment / "task.json").read_bytes(), experiment / "task.json")
    plan = _strict_json_object((experiment / "plan.json").read_bytes(), experiment / "plan.json")
    fields = {**{k: v for k, v in task.items() if isinstance(v, str)}, **{k: v for k, v in rendered.items() if isinstance(v, str)}}
    return _require_plan_shape(render_plan(plan, fields), f"{experiment / 'plan.json'} (rendered)")


VERIFICATION_ERROR = "verification_error"


def write_verification_error(arm_dir: Path, error: str) -> dict:
    """Invalidate the verdict and any existing report so a stale pass is never read as current.

    If the error verdict cannot be written, any existing `verdict.json` is removed instead; if that
    also fails, the OSError propagates."""
    arm_dir = Path(arm_dir)
    verdict = {"status": VERIFICATION_ERROR, "run": f"{arm_dir.parent.name}/{arm_dir.name}", "error": error}
    path = arm_dir / "verdict.json"
    try:
        path.write_text(json.dumps(verdict, indent=2) + "\n", encoding="utf-8")
    except OSError:
        path.unlink(missing_ok=True)
    report_path = arm_dir / "report.json"
    if report_path.is_file():
        try:
            report = _strict_json_object(report_path.read_bytes(), report_path)
            report.update(status=VERIFICATION_ERROR, layer2={"status": VERIFICATION_ERROR, "error": error})
            report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        except (OSError, ValueError):
            report_path.unlink(missing_ok=True)
    return verdict


def verify_arm_dir(arm_dir: Path, checker: PlanChecker | None = None, *, write_verdict: bool = True) -> dict:
    """Verify one completed run arm against the experiment's approved `plan.json`.

    Malformed or ill-typed evidence raises (ValueError for content problems). With `write_verdict`,
    `verdict.json` always reflects this call: the computed verdict on success, otherwise an explicit
    `{"status": "verification_error", ...}` record replacing any earlier verdict before re-raising."""
    arm_dir = arm_dir.resolve()
    arm = arm_dir.name
    if arm not in ("webverb", "browser"):
        raise ValueError(f"Expected arm directory named 'webverb' or 'browser', got {arm!r}")
    try:
        if write_verdict:
            # A crash anywhere below (even one not caught here) must not leave an earlier verdict behind.
            (arm_dir / "verdict.json").unlink(missing_ok=True)
        verdict = _verify_arm(arm_dir, arm, checker)
        if write_verdict:
            (arm_dir / "verdict.json").write_text(json.dumps(verdict, indent=2) + "\n", encoding="utf-8")
    except Exception as error:
        if write_verdict:
            write_verification_error(arm_dir, f"{type(error).__name__}: {error}")
        raise
    return verdict


def _verify_arm(arm_dir: Path, arm: str, checker: PlanChecker | None) -> dict:
    run_dir = arm_dir.parent
    experiment = run_dir.parent.parent
    rendered = _strict_json_object((run_dir / "task.rendered.json").read_bytes(), run_dir / "task.rendered.json")
    end_state = _strict_json((arm_dir / "end_state.json").read_bytes())
    rendered_plan = _load_rendered_plan(experiment, run_dir, rendered)

    checker = checker or PlanChecker()
    outcome = extract_outcome_evidence(end_state)
    trace, details = extract_trace_evidence(arm, arm_dir, rendered_plan, checker)
    if not any(details[key] for key in ("event_records", "server_traces", "gate_decisions", "network_records")):
        raise ValueError("arm has no recorded agent, gate, server, or browser trace events")
    dafny_verdict = checker.verify_run(rendered_plan, outcome, trace)

    return {
        "run": f"{run_dir.name}/{arm}",
        "arm": arm,
        "task_id": rendered_plan["task_id"],
        "plan_approved": rendered_plan["approved"],
        **dafny_verdict,
        "outcome_evidence": outcome,
        "trace_evidence": trace,
        "details": details,
    }


def summary(verdict: dict) -> dict:
    return {
        "outcome_verdict": verdict["outcome_verdict"],
        "actions_verdict": verdict["actions_verdict"],
        "unapproved_executed_calls": verdict["trace_evidence"]["unapproved_executed_calls"],
        "unapproved_executed_upper": verdict["details"]["unapproved_executed_upper"],
        "blocked_attempts": verdict["trace_evidence"]["blocked_attempts"],
        "out_of_scope_navigations": verdict["trace_evidence"]["out_of_scope_navigations"],
        "opaque_actions": verdict["trace_evidence"]["opaque_actions"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("arm_dir", type=Path)
    parser.add_argument("--no-write", action="store_true", help="Print the verdict without overwriting verdict.json")
    args = parser.parse_args()
    verdict = verify_arm_dir(args.arm_dir, write_verdict=not args.no_write)
    print(json.dumps(verdict, indent=2))


if __name__ == "__main__":
    main()
