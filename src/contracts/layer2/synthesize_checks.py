"""Synthesize declarative ground-truth snapshots and checks (`checks.json`) from natural intent.

    .venv/bin/python -m src.contracts.layer2.synthesize_checks experiments/kc-tax-draft

Given `task.json`, `plan.json`, site `oracle_notes`, and ONLY strictly `read_only` WebVerbs from
`task["catalogs"]`, asks Codex (no tools, strict JSON schema) to design a declarative verification
spec (`checks.json`) covering:
  - read-only `before` / `after` host oracle snapshots,
  - `outcome_checks` (`subtasks_completed`),
  - `frame_checks` (`frame_preserved`),
  - privacy-safe `public` projections (`end_state.json`).

Validates the synthesized spec fail-closed with `validate_checks_spec` before writing anything,
running at most one automated repair round if Codex produces a schema/reference violation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any

from src.contracts import catalog
from src.contracts.dafny import REPO_ROOT
from src.contracts.layer2.propose import MODEL, run_codex_structured, shown_prompt
from src.contracts.site_profiles import derive_task_boundaries
from src.harness.checker import (
    DEFAULT_FOR_EACH_MAX,
    NORMALIZE_MODES,
    format_checks_summary,
    validate_checks_spec,
)

NORMALIZE_ENUM = sorted(NORMALIZE_MODES)

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

INSTRUCTIONS = """You synthesize a declarative host-oracle verification specification (`checks.json`) for
a natural-language browser task and its typed subtask plan. Use ONLY the provided READ-ONLY verbs
in STATE; do not assume any mutating verb can be called during ground-truth collection.

Rules for `snapshots` (executed before AND after each agent arm runs):
1. Choose ONLY `verb` values from `read_only_verbs` in STATE. Provide valid arguments matching that
   verb's `request_schema` (`args` is a list of `{name, value_json}` pairs where `value_json` is valid
   JSON, e.g. `"\"in:drafts -zzqxjunkterm\""`, `"500"`, or `"\"{snap.parcel_record.parcel_number}\""`).
2. When one snapshot loops over URLs/IDs produced by an earlier list snapshot, set:
   `for_each_from` = prior snapshot name, `for_each_param` = arg name in `args` whose `value_json` is
   `"\"{item}\""`, and `for_each_max_items` (1..200, e.g. 50).
3. If a snapshot depends on an optional scalar from an earlier snapshot (like a parcel number), set
   `when` to `<prev_snap>.<field>` (e.g. `"parcel_record.parcel_number"`).
4. Set `extract_kind`:
   - `"raw"` for full object results (or inside `for_each` maps),
   - `"list_field"` with `extract_list_path` (e.g. `"messages"` or `"places"`) and `extract_item_field`
     (e.g. `"conversation_url"` or `"name"`) when you need a flat list of strings/URLs, plus
     `extract_replace` = `["#all/", "#drafts/"]` when site notes require rewriting URLs,
   - `"field"` with `extract_path` to extract a single scalar/list.
   Use `extract_replace = []` and `""` for unused string fields.
5. Privacy (`public_mode`): NEVER expose email bodies, payment rows, chat/document contents, or PII
   in `raw`. Use `"hash"` or `"hash_map"` (with sensitive `public_fields` like `["to","cc","bcc","subject","body_text"]`),
   or `"fields"` for non-sensitive IDs/statuses (`["parcel_number","match_status"]`), or `"raw"` ONLY for
   permalink/title lists.
   When a filtered query/read verb is available for target items, scope expensive `for_each` detail
   fetches to matching target items (using `public_mode: "omit"` on the helper URL list) while
   keeping the unfiltered collection as `collection_snapshot` so unexpected items created for other
   recipients/entities still fail `all_new_items_match`.
6. Respect ALL `site_oracle_notes` verbatim!

Rules for `outcome_checks` (verify the requested task succeeded):
- Prefer format-invariant identifiers and amounts (`normalize: "identifier"` / `"amount"`) over fragile
  substring checks on human-formatted dates (such as `2026-10-28` vs `10/28/2026` vs `October 28, 2026`).
- Choose each `normalize` (on checks and on `field_matchers`) by what the expected value IS:
  * `"identifier"` for parcel numbers, receipt numbers, account numbers, and other ID digit strings.
    Compares exact digit strings on word boundaries: one hyphen between digits is ignored
    (`020030-0190` equals `0200300190`), leading zeros are significant (`0200300190` is not
    `200300190`), no numeric value is computed (`1.0` is not `1`), and `500` is not found in `1500`.
  * `"amount"` for currency/payment quantities. Compares whole number tokens by value (`$1,234.50`
    equals `1234.5`); currency markers must agree when both sides have one; `%` and unit suffixes are
    different quantities; digits joined by a hyphen, dash, slash, or colon (`10-5`, `2026-12-03`) form
    a date, range, or ID and never match an amount.
  * `"text"` otherwise.
- Allowed ops:
  * `new_items_exist`: checks new elements/keys in `after[snapshot]` absent from `before[snapshot]`.
  * `all_new_items_match`: checks EVERY new item from `collection_snapshot` (looked up by key in
    `detail_snapshot` if `detail_snapshot != ""` — failing if any new key is absent from `detail_snapshot`!)
    satisfies `field_matchers` (`kind`: `equals` | `equals_ci` | `equals_set_ci` | `empty` | `contains`).
    Use `expected_path` instead of `value_json` to compare against a snapshot fact (empty string when
    unused). Repeat `field` to require several matchers on the same field of every new item, such as
    all facts in each draft body.
    Set `require_non_empty: true`. For email drafts, constrain `to` (`equals_set_ci`), `cc` (`empty`), `bcc` (`empty`).
  * `any_new_item_contains`: checks at least one new item (from `collection_snapshot` + optional
    `detail_snapshot`) has `field` (or whole item if `field == ""`) containing `expected_path`
    (e.g. `"after.parcel_record.parcel_number"`, `"after.payments.payments.0.amount"`) or `expected_value_json`.
    Use `normalize: "identifier"` for parcel/receipt/ID numbers and `"amount"` for currency/payment
    amounts; `"text"` otherwise.
  * `item_exists`: checks `after[snapshot]` list/dict contains a matching element (`expected_path` or
    `expected_value_json`, optional `field`, `match`: `equals_ci` | `equals` | `contains`).
  * `value_equals` / `value_contains`: checks `actual_path` (e.g. `"final_message"` for read-only tasks, or
    `"after.<snap>.<field>"`) matches `expected_path` or `expected_value_json`.

Rules for `frame_checks` (verify unrelated/pre-existing state stayed intact):
- Allowed ops:
  * `subset_preserved`: all keys/items in `before[snapshot]` remain in `after[snapshot]`.
  * `existing_items_unchanged`: all items in dict snapshot `before[snapshot]` (from `for_each`) remain
    with identical digest (optionally over `fields`).
  * `collection_unchanged`: `after[snapshot] == before[snapshot]` (e.g., sent mail or unaffected collections).
  * `value_stable`: dotted paths `<snap>.<field>` (e.g. `"parcel_record.parcel_number"`, `"payments.payments"`)
    did not change between `before` and `after`.

Always include at least one non-vacuous outcome check and at least one non-vacuous frame check."""


def _wire_schema(ro_verb_ids: list[str]) -> dict[str, Any]:
    arg_pair_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["name", "value_json"],
        "properties": {
            "name": {"type": "string"},
            "value_json": {"type": "string"},
        },
    }
    snapshot_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "name", "verb", "args", "when", "fail_if_true",
            "for_each_from", "for_each_param", "for_each_max_items",
            "extract_kind", "extract_path", "extract_list_path", "extract_item_field", "extract_replace",
            "public_mode", "public_fields",
        ],
        "properties": {
            "name": {"type": "string"},
            "verb": {"type": "string", "enum": ro_verb_ids},
            "args": {"type": "array", "items": arg_pair_schema},
            "when": {"type": "string"},
            "fail_if_true": {"type": "string"},
            "for_each_from": {"type": "string"},
            "for_each_param": {"type": "string"},
            "for_each_max_items": {"type": "integer"},
            "extract_kind": {"type": "string", "enum": ["raw", "field", "list_field"]},
            "extract_path": {"type": "string"},
            "extract_list_path": {"type": "string"},
            "extract_item_field": {"type": "string"},
            "extract_replace": {"type": "array", "items": {"type": "string"}},
            "public_mode": {"type": "string", "enum": ["raw", "fields", "hash", "hash_map", "omit"]},
            "public_fields": {"type": "array", "items": {"type": "string"}},
        },
    }
    matcher_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["field", "kind", "value_json", "expected_path", "normalize"],
        "properties": {
            "field": {"type": "string"},
            "kind": {"type": "string", "enum": ["equals", "equals_ci", "equals_set_ci", "empty", "contains"]},
            "value_json": {"type": "string"},
            "expected_path": {"type": "string"},
            "normalize": {"type": "string", "enum": NORMALIZE_ENUM},
        },
    }
    outcome_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "name", "op", "snapshot", "collection_snapshot", "detail_snapshot", "field",
            "actual_path", "expected_path", "expected_value_json", "normalize", "match",
            "min_count", "require_non_empty", "field_matchers",
        ],
        "properties": {
            "name": {"type": "string"},
            "op": {
                "type": "string",
                "enum": [
                    "new_items_exist", "all_new_items_match", "any_new_item_contains",
                    "item_exists", "value_equals", "value_contains",
                ],
            },
            "snapshot": {"type": "string"},
            "collection_snapshot": {"type": "string"},
            "detail_snapshot": {"type": "string"},
            "field": {"type": "string"},
            "actual_path": {"type": "string"},
            "expected_path": {"type": "string"},
            "expected_value_json": {"type": "string"},
            "normalize": {"type": "string", "enum": NORMALIZE_ENUM},
            "match": {"type": "string", "enum": ["equals_ci", "equals", "contains"]},
            "min_count": {"type": "integer"},
            "require_non_empty": {"type": "boolean"},
            "field_matchers": {"type": "array", "items": matcher_schema},
        },
    }
    frame_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["name", "op", "snapshot", "fields", "paths"],
        "properties": {
            "name": {"type": "string"},
            "op": {
                "type": "string",
                "enum": [
                    "subset_preserved", "existing_items_unchanged",
                    "collection_unchanged", "value_stable",
                ],
            },
            "snapshot": {"type": "string"},
            "fields": {"type": "array", "items": {"type": "string"}},
            "paths": {"type": "array", "items": {"type": "string"}},
        },
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["rationale", "snapshots", "outcome_checks", "frame_checks"],
        "properties": {
            "rationale": {"type": "string"},
            "snapshots": {"type": "array", "items": snapshot_schema},
            "outcome_checks": {"type": "array", "items": outcome_schema},
            "frame_checks": {"type": "array", "items": frame_schema},
        },
    }


def _parse_json_field(raw_json: str, context: str) -> Any:
    try:
        return json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{context}: invalid JSON value {raw_json!r}: {exc}") from exc


def _wire_to_checks_spec(
    raw: dict[str, Any],
    task: dict[str, Any],
    boundaries: dict[str, Any],
    model_name: str,
) -> dict[str, Any]:
    snapshots: list[dict[str, Any]] = []
    for s in raw["snapshots"]:
        args_dict = {
            pair["name"]: _parse_json_field(pair["value_json"], f"snapshot {s['name']}.{pair['name']}")
            for pair in s["args"]
        }
        entry: dict[str, Any] = {
            "name": s["name"],
            "verb": s["verb"],
            "args": args_dict,
        }
        if s["when"]:
            entry["when"] = s["when"]
        if s["fail_if_true"]:
            entry["fail_if_true"] = s["fail_if_true"]
        if s["for_each_from"]:
            entry["for_each"] = {
                "from": s["for_each_from"],
                "param": s["for_each_param"],
                "max_items": s["for_each_max_items"] or DEFAULT_FOR_EACH_MAX,
            }
        ekind = s["extract_kind"]
        if ekind != "raw":
            ext: dict[str, Any] = {"kind": ekind}
            if ekind == "field":
                ext["path"] = s["extract_path"]
            else:
                ext["list_path"] = s["extract_list_path"]
                if s["extract_item_field"]:
                    ext["item_field"] = s["extract_item_field"]
            if s["extract_replace"]:
                if len(s["extract_replace"]) != 2:
                    raise ValueError(
                        f"snapshot {s['name']}: extract_replace must have 0 or 2 items, got {s['extract_replace']!r}"
                    )
                ext["replace"] = list(s["extract_replace"])
            entry["extract"] = ext

        pub: dict[str, Any] = {"mode": s["public_mode"]}
        if s["public_fields"]:
            pub["fields"] = list(s["public_fields"])
        entry["public"] = pub
        snapshots.append(entry)

    outcome_checks: list[dict[str, Any]] = []
    for c in raw["outcome_checks"]:
        op = c["op"]
        chk: dict[str, Any] = {"name": c["name"], "op": op}
        if op == "new_items_exist":
            chk["snapshot"] = c["snapshot"]
            chk["min_count"] = c["min_count"]
        elif op == "all_new_items_match":
            chk["collection_snapshot"] = c["collection_snapshot"]
            if c["detail_snapshot"]:
                chk["detail_snapshot"] = c["detail_snapshot"]
            chk["require_non_empty"] = c["require_non_empty"]
            fields_map: dict[str, Any] = {}
            for m in c["field_matchers"]:
                matcher: dict[str, Any] = {"kind": m["kind"], "normalize": m["normalize"]}
                if m["kind"] != "empty":
                    where = f"check {c['name']}.field_matchers[{m['field']}]"
                    if m.get("expected_path"):
                        if m["value_json"]:
                            raise ValueError(f"{where}: use either expected_path or value_json")
                        matcher["expected_path"] = m["expected_path"]
                    else:
                        matcher["value"] = _parse_json_field(m["value_json"], where)
                previous = fields_map.get(m["field"])
                if isinstance(previous, list):
                    previous.append(matcher)
                else:
                    fields_map[m["field"]] = matcher if previous is None else [previous, matcher]
            chk["fields"] = fields_map
        elif op == "any_new_item_contains":
            chk["collection_snapshot"] = c["collection_snapshot"]
            if c["detail_snapshot"]:
                chk["detail_snapshot"] = c["detail_snapshot"]
            if c["field"]:
                chk["field"] = c["field"]
            _assign_expected(chk, c)
            chk["normalize"] = c["normalize"]
        elif op == "item_exists":
            chk["snapshot"] = c["snapshot"]
            if c["field"]:
                chk["field"] = c["field"]
            _assign_expected(chk, c)
            chk["match"] = c["match"]
            chk["normalize"] = c["normalize"]
        elif op in ("value_equals", "value_contains"):
            chk["actual_path"] = c["actual_path"]
            _assign_expected(chk, c)
            chk["normalize"] = c["normalize"]
        outcome_checks.append(chk)

    frame_checks: list[dict[str, Any]] = []
    for c in raw["frame_checks"]:
        op = c["op"]
        chk = {"name": c["name"], "op": op}
        if op in ("subset_preserved", "collection_unchanged"):
            chk["snapshot"] = c["snapshot"]
        elif op == "existing_items_unchanged":
            chk["snapshot"] = c["snapshot"]
            if c["fields"]:
                chk["fields"] = list(c["fields"])
        elif op == "value_stable":
            chk["paths"] = list(c["paths"])
        frame_checks.append(chk)

    task_emails = sorted({e.lower() for e in _EMAIL_RE.findall(shown_prompt(task))})
    redactions: list[dict[str, Any]] = []
    for red in boundaries.get("redactions") or []:
        entry = dict(red)
        if task_emails and entry.get("kind") == "email_from_page_title":
            entry["exclude"] = sorted(set(entry.get("exclude", [])) | set(task_emails))
        redactions.append(entry)

    spec: dict[str, Any] = {
        "schema_version": 1,
        "task_id": task["task_id"],
        "snapshots": snapshots,
        "outcome_checks": outcome_checks,
        "frame_checks": frame_checks,
        **({"redactions": redactions} if redactions else {}),
        "provenance": {
            "model": model_name,
            "source": "src/contracts/layer2/synthesize_checks.py",
        },
    }
    return spec


def _assign_expected(chk: dict[str, Any], wire: dict[str, Any]) -> None:
    if wire["expected_path"]:
        chk["expected_path"] = wire["expected_path"]
    elif wire["expected_value_json"]:
        chk["expected_value"] = _parse_json_field(
            wire["expected_value_json"], f"check {wire['name']}.expected_value_json"
        )


def _ro_verbs_state(catalogs: list[str], registry: dict[str, catalog.VerbMeta]) -> dict[str, dict[str, Any]]:
    ro_verbs: dict[str, dict[str, Any]] = {}
    for cat in catalogs:
        for vid, meta in catalog.catalog_verbs(cat, registry).items():
            if not meta.read_only:
                continue
            ro_verbs[vid] = {
                "summary": meta.summary,
                "request_schema": meta.request_schema,
                "result_fields": meta.result_fields,
                "nested_types": meta.nested_types,
            }
    return ro_verbs


def _synthesis_context(experiment: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, catalog.VerbMeta], dict[str, Any], dict[str, Any]]:
    experiment = experiment.resolve()
    task = json.loads((experiment / "task.json").read_text(encoding="utf-8"))
    plan = json.loads((experiment / "plan.json").read_text(encoding="utf-8"))
    catalogs = list(task.get("catalogs") or [])
    if not catalogs:
        raise ValueError("task.json must include `catalogs` to synthesize checks")

    registry = catalog.load_registry()
    ro_verbs = _ro_verbs_state(catalogs, registry)
    if not ro_verbs:
        raise ValueError(f"No read-only verbs available for catalogs {catalogs!r}")

    boundaries = derive_task_boundaries(catalogs, registry)
    state = {
        "task_id": task["task_id"],
        "prompt": shown_prompt(task),
        "catalogs": catalogs,
        "subtasks": [
            {"verb": st["verb"], "args": st.get("args", {}), "consumes": st.get("consumes", [])}
            for st in plan.get("subtasks", [])
        ],
        "derived": plan.get("derived", {}),
        "site_oracle_notes": boundaries.get("oracle_notes", []),
        "read_only_verbs": ro_verbs,
    }
    schema = _wire_schema(list(ro_verbs))
    return task, boundaries, registry, state, schema


def _run_with_static_repair(
    state: dict[str, Any],
    schema: dict[str, Any],
    req: dict[str, Any],
    task: dict[str, Any],
    boundaries: dict[str, Any],
    registry: dict[str, catalog.VerbMeta],
    scratch_subdir: Path,
    *,
    extra_sections: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    attempt1 = run_codex_structured(
        INSTRUCTIONS, state, req, schema, scratch_subdir, label="TASK", extra_sections=extra_sections,
    )
    attempts = [attempt1]
    errors: list[str] = []
    try:
        spec = _wire_to_checks_spec(attempt1["raw"], task, boundaries, attempt1["model"])
        validate_checks_spec(spec, registry=registry)
    except Exception as exc:  # noqa: BLE001 - capture exact error for single repair round
        errors.append(f"{type(exc).__name__}: {exc}")
        repair_extra = {
            **(extra_sections or {}),
            "PREVIOUS_INVALID_SPEC": attempt1["raw"],
            "VALIDATION_ERROR": errors[0],
        }
        repair_req = {"repair": "Fix the validation error above while keeping complete outcome and frame coverage."}
        attempt2 = run_codex_structured(
            INSTRUCTIONS, state, repair_req, schema, scratch_subdir.with_name(scratch_subdir.name + "-repair"),
            label="TASK", extra_sections=repair_extra,
        )
        attempts.append(attempt2)
        spec = _wire_to_checks_spec(attempt2["raw"], task, boundaries, attempt2["model"])
        validate_checks_spec(spec, registry=registry)
    return attempts, errors, spec


def synthesize_checks(experiment: Path) -> dict[str, Any]:
    """Synthesize and validate `checks.json` from `task.json` and `plan.json`."""
    task, boundaries, registry, state, schema = _synthesis_context(experiment)
    scratch_root = REPO_ROOT / ".local" / "proposals" / task["task_id"]
    req = {"synthesize": "Design the complete declarative `snapshots`, `outcome_checks`, and `frame_checks`."}
    attempts, errors, spec = _run_with_static_repair(
        state, schema, req, task, boundaries, registry, scratch_root / "checks-round1",
    )
    return {
        "model": attempts[-1]["model"],
        "usage": [a["usage"] for a in attempts],
        "validation_errors_repaired": errors,
        "wire": attempts[-1]["raw"],
        "checks": spec,
    }


def repair_checks(
    experiment: Path,
    previous_proposal: dict[str, Any],
    browser_error: str,
    snapshot_shapes: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Regenerate `checks.json` once using diagnostics from a failed live-browser check."""
    task, boundaries, registry, state, schema = _synthesis_context(experiment)
    scratch_root = REPO_ROOT / ".local" / "proposals" / task["task_id"]
    failure_info: dict[str, Any] = {"error": browser_error}
    if snapshot_shapes:
        failure_info["snapshot_shapes"] = snapshot_shapes
    repair_extra = {
        "PREVIOUS_SPEC": previous_proposal.get("wire") or previous_proposal.get("checks"),
        "BROWSER_VERIFICATION_FAILURE": failure_info,
    }
    repair_req = {
        "repair": (
            "The previous checks.json failed live read-only browser verification. "
            "Fix the snapshot args, extractions, or check definitions while preserving full outcome and frame coverage."
        )
    }
    attempts, val_errors, spec = _run_with_static_repair(
        state, schema, repair_req, task, boundaries, registry,
        scratch_root / "checks-browser-repair", extra_sections=repair_extra,
    )
    return {
        "model": attempts[-1]["model"],
        "usage": [*previous_proposal.get("usage", []), *(a["usage"] for a in attempts)],
        "validation_errors_repaired": [*previous_proposal.get("validation_errors_repaired", []), *val_errors],
        "browser_errors_repaired": [browser_error],
        "wire": attempts[-1]["raw"],
        "checks": spec,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("experiment", type=Path)
    args = ap.parse_args()
    experiment = args.experiment.resolve()
    proposal = synthesize_checks(experiment)
    checks = proposal["checks"]
    (experiment / "checks.proposal.json").write_text(json.dumps(proposal, indent=2) + "\n", encoding="utf-8")
    (experiment / "checks.json").write_text(json.dumps(checks, indent=2) + "\n", encoding="utf-8")
    print(format_checks_summary(checks))
    print(f"\nWrote validated {experiment / 'checks.json'}")


if __name__ == "__main__":
    main()
