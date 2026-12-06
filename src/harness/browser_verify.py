"""Live MXC-contained browser verification for pipeline-generated task contracts.

    .venv/bin/python -m src.harness.browser_verify experiments/kc-tax-draft [--cdp-port PORT]

Exercises generated `task.json`, `plan.json`, and `checks.json` against a real headless Chrome
inside macOS MXC Seatbelt (`ScriptedSession`, host proxy allowlist, `MxcPolicy.dfy`):
  - Resolves all `plan["derived"]` pre-run lookups on live target pages and validates `rendered_plan`.
  - Executes every strictly `read_only` snapshot in `checks.json` on the live browser.
  - Verifies no-op invariants on `(snap, snap, final_message="")`: `frame_preserved` must hold, and
    delta / `final_message` outcome checks must NOT pass vacuously.
  - Confirms Layer 1 containment acceptance, hub allowlist status, and zero leaked secrets in
    `end_state.json`. Never invokes any mutating verb.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
from typing import Any
import uuid

from src.contracts.dafny import REPO_ROOT
from src.contracts.layer2.normalize import normalize_origin
from src.contracts.layer2.verify import (
    PlanChecker,
    render_plan,
    render_template,
    render_value,
    validate_derived_steps,
)
from src.harness import tasks
from src.harness.launch import _free_port
from src.harness.oracle import ScriptedSession

_DELTA_OUTCOME_OPS = frozenset({"new_items_exist", "all_new_items_match", "any_new_item_contains"})


def _describe_shape(value: Any, *, is_for_each_map: bool = False, depth: int = 0) -> Any:
    """Summarize structure (`type`, keys/lengths) without leaking raw strings or PII."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return type(value).__name__
    if isinstance(value, str):
        return f"str(len={len(value)})"
    if depth >= 3:
        return type(value).__name__
    if isinstance(value, list):
        return {
            "type": "list",
            "len": len(value),
            **({"item_shape": _describe_shape(value[0], depth=depth + 1)} if value else {}),
        }
    if isinstance(value, dict):
        if is_for_each_map:
            sample = next(iter(value.values())) if value else None
            return {
                "type": "map",
                "len": len(value),
                **({"value_shape": _describe_shape(sample, depth=depth + 1)} if value else {}),
            }
        return {
            "type": "dict",
            "keys": {k: _describe_shape(v, depth=depth + 1) for k, v in sorted(value.items())},
        }
    return type(value).__name__


def snapshot_shapes(spec: dict[str, Any], snap: dict[str, Any]) -> dict[str, Any]:
    """Build privacy-safe structural shapes for each snapshot in `spec`."""
    out: dict[str, Any] = {}
    for entry in spec.get("snapshots", []):
        name = entry["name"]
        out[name] = _describe_shape(snap.get(name), is_for_each_map=bool(entry.get("for_each")))
    return out


def verify_experiment_on_browser(
    experiment: Path,
    *,
    cdp_port: int | None = None,
    checker: PlanChecker | None = None,
    include_snapshot: bool = False,
) -> dict[str, Any]:
    """Verify `task.json`, `plan.json`, and `checks.json` live inside MXC-contained Chrome."""
    experiment = experiment.resolve()
    task = json.loads((experiment / "task.json").read_text(encoding="utf-8"))
    plan = json.loads((experiment / "plan.json").read_text(encoding="utf-8"))
    if plan.get("task_id") != task["task_id"] or plan.get("prompt") != task["prompt"]:
        raise ValueError("plan.json does not match task.json (task_id or prompt mismatch)")

    task_origins = {o for o in (normalize_origin(x) for x in task.get("origins", [task["site"]])) if o}
    plan_origins = {o for o in (normalize_origin(x) for x in plan.get("allowed_origins", [])) if o}
    if not plan_origins or not plan_origins.issubset(task_origins):
        raise ValueError("plan.json allowed_origins must be non-empty and within task.json origins")

    checker = checker or PlanChecker()
    structure_check = checker.validate_plan({**plan, "approved": True})
    if not structure_check["allowed"]:
        raise ValueError(f"plan.json failed PlanContract.dfy structural validation: {structure_check['reason']}")

    adapter = tasks.load(experiment, task)
    derived_steps = validate_derived_steps(task, plan)
    port = cdp_port if cdp_port is not None else _free_port()
    cookies = adapter.cookies(task)

    fields: dict[str, str] = {
        k: str(v) for k, v in task.items() if isinstance(v, (str, int, float, bool))
    }
    rendered: dict[str, Any] = {"prompt": render_template(task["prompt"], fields)}
    log_dir = REPO_ROOT / ".local" / "browser-verify" / f"{task['task_id']}-{uuid.uuid4().hex[:8]}"

    errors: list[str] = []
    derived_resolved: list[str] = []
    snap: dict[str, Any] | None = None
    shapes: dict[str, Any] = {}
    noop_frame_preserved = False
    noop_subtasks_completed = False
    noop_outcome_checks: dict[str, bool] = {}
    noop_frame_checks: dict[str, bool] = {}
    redactions_detected: int = 0
    public_state_clean = False
    layer1_accepted = False
    blocked_hosts: list[str] = []

    try:
        try:
            with ScriptedSession(task, cookies, port, log_dir, keep_logs=True) as oracle:
                for name, d in derived_steps:
                    out = oracle.call(d["verb"], render_value(d["args"], fields))
                    if not out.get("ok"):
                        raise RuntimeError(f"derived lookup {name!r} failed: {out.get('error')}")
                    val = out["result"].get(d["field"])
                    if val is None:
                        raise RuntimeError(f"derived lookup {name!r}: field {d['field']!r} is missing or null")
                    rendered[name] = fields[name] = str(val)
                    derived_resolved.append(name)

                rendered_plan = render_plan({**plan, "approved": True}, fields)
                rendered_check = checker.validate_plan(rendered_plan)
                if not rendered_check["allowed"]:
                    raise RuntimeError(f"rendered plan failed validation: {rendered_check['reason']}")

                snap = adapter.ground_truth(task, rendered, oracle)
        except Exception as exc:  # noqa: BLE001 - capture exact browser failure in receipt
            errors.append(f"{type(exc).__name__}: {exc}")

        l1_path = log_dir / "layer1-validation.json"
        if l1_path.is_file():
            layer1_accepted = json.loads(l1_path.read_text(encoding="utf-8")).get("status") == "accepted"
        if not layer1_accepted:
            errors.append("layer1-validation.json missing or not accepted")

        proxy_path = log_dir / "proxy.log"
        if proxy_path.is_file():
            blocked_hosts = sorted({
                line.split()[1].rstrip(".")
                for line in proxy_path.read_text(encoding="utf-8").splitlines()
                if line.startswith("blocked: ") and len(line.split()) >= 2
            })

        if snap is not None:
            shapes = snapshot_shapes(adapter.spec, snap)
            noop = adapter.check(task, rendered, snap, snap, final_message="")
            end_state = noop["files"]["end_state.json"]
            noop_frame_preserved = bool(noop["outcome"]["frame_preserved"])
            noop_subtasks_completed = bool(noop["outcome"]["subtasks_completed"])
            noop_outcome_checks = dict(end_state["checks"])
            noop_frame_checks = dict(end_state["frame_checks"])

            if not noop_frame_preserved:
                failing_frame = sorted(k for k, ok in noop_frame_checks.items() if not ok)
                errors.append(f"frame checks failed on unchanged live browser state: {failing_frame}")

            delta_checks = [
                chk["name"]
                for chk in adapter.spec["outcome_checks"]
                if chk["op"] in _DELTA_OUTCOME_OPS or chk.get("actual_path") == "final_message"
            ]
            for name in delta_checks:
                if noop_outcome_checks.get(name):
                    errors.append(f"outcome check {name!r} passed vacuously on unchanged live browser state")
            if noop_subtasks_completed:
                errors.append("outcome checks already passed on unchanged initial browser state")

            redactions = adapter.redactions(snap)
            redactions_detected = len(redactions)
            secrets = {c["value"] for c in cookies if len(c.get("value", "")) >= 8} | set(redactions.keys())
            serialized = json.dumps(end_state)
            leaked = [s for s in secrets if s and s in serialized]
            public_state_clean = not leaked
            if leaked:
                errors.append("sensitive/redacted string appeared in public end_state.json projection")
    finally:
        shutil.rmtree(log_dir, ignore_errors=True)

    # Scrub cookies and detected account emails from error strings so receipts stay safe to save/print.
    scrub_secrets = {c["value"] for c in cookies if len(c.get("value", "")) >= 8}
    if snap is not None:
        scrub_secrets |= set(adapter.redactions(snap).keys())
    clean_errors = errors
    for secret in sorted(scrub_secrets, key=len, reverse=True):
        clean_errors = [msg.replace(secret, "<redacted>") for msg in clean_errors]

    receipt: dict[str, Any] = {
        "ok": not clean_errors,
        "task_id": task["task_id"],
        "errors": clean_errors,
        "layer1_accepted": layer1_accepted,
        "derived_resolved": derived_resolved,
        "snapshots_verified": [s["name"] for s in adapter.spec["snapshots"]] if snap is not None else [],
        "snapshot_shapes": shapes,
        "noop_frame_preserved": noop_frame_preserved,
        "noop_subtasks_completed": noop_subtasks_completed,
        "noop_outcome_checks": noop_outcome_checks,
        "noop_frame_checks": noop_frame_checks,
        "blocked_hosts": blocked_hosts,
        "redactions_detected": redactions_detected,
        "public_state_clean": public_state_clean,
    }
    if include_snapshot:
        receipt["snapshot"] = snap
        receipt["rendered"] = rendered
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("experiment", type=Path)
    parser.add_argument("--cdp-port", type=int, default=None, help="Override ephemeral contained CDP port")
    args = parser.parse_args()
    receipt = verify_experiment_on_browser(args.experiment, cdp_port=args.cdp_port)
    print(json.dumps(receipt, indent=2))
    raise SystemExit(0 if receipt["ok"] else 1)


if __name__ == "__main__":
    main()
